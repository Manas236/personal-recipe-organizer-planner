import os
from flask import Flask, render_template, request, g, redirect, url_for, flash
import datetime
import click
import json

# --- Flask Application Setup ---
app = Flask(__name__)
# A strong secret key is crucial for production. Use environment variables.
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'default_fallback_secret_key_replace_in_production_with_env_var_or_a_strong_random_string')
app.config['DATA_FILE'] = 'recipe_organizer_data.json'

# --- Data Loading and Saving ---

def load_data():
    """Loads data from the JSON file."""
    if not os.path.exists(app.config['DATA_FILE']):
        return {"recipes": [], "meal_plan": []}
    with open(app.config['DATA_FILE'], 'r') as f:
        try:
            data = json.load(f)
            # Ensure all keys exist and have default values if missing
            data.setdefault('recipes', [])
            data.setdefault('meal_plan', [])
            for recipe in data['recipes']:
                recipe.setdefault('created_at', datetime.datetime.now().isoformat())
                recipe.setdefault('cooking_time', None)
                recipe.setdefault('category', None)
                recipe.setdefault('tags', [])
            for meal_entry in data['meal_plan']:
                meal_entry.setdefault('id', len(data['meal_plan']) + 1) # Basic ID generation
            return data
        except json.JSONDecodeError:
            # Handle case where file is empty or corrupted
            return {"recipes": [], "meal_plan": []}

def save_data(data):
    """Saves data to the JSON file."""
    with open(app.config['DATA_FILE'], 'w') as f:
        json.dump(data, f, indent=4)

# Global data storage
_app_data = load_data()
_next_recipe_id = max([r.get('id', 0) for r in _app_data['recipes']], default=0) + 1
_next_meal_plan_id = max([mp.get('id', 0) for mp in _app_data['meal_plan']], default=0) + 1


def get_db_data():
    """Provides access to the loaded application data."""
    # In a real application, this might involve more complex synchronization or locking
    # For this example, we'll assume direct access is fine after loading.
    # However, `load_data` should be called to ensure we have the latest data,
    # especially if multiple processes were involved (which isn't the case with Flask's default runner).
    # Since we're using a single global variable, we need to make sure it's updated.
    global _app_data
    return _app_data

# --- Schema Definition (conceptual, data is in JSON) ---
# No explicit schema definition is needed for JSON storage,
# but we'll maintain the structure conceptually.

# --- Utility Functions for Data Handling ---
def parse_list_input(text_input):
    """Parses a comma-separated string into a cleaned, sorted list of unique items."""
    if not text_input:
        return []
    items = [item.strip().lower() for item in text_input.split(',') if item.strip()]
    return sorted(list(set(items)))

def format_list_output(items_list):
    """Formats a list back into a comma-separated string for display/storage."""
    if not items_list:
        return ""
    if isinstance(items_list, str):
        return items_list
    return ", ".join(items_list)

def get_recipe_by_id(recipe_id):
    """Retrieves a recipe by its ID from the loaded data."""
    data = get_db_data()
    for recipe in data['recipes']:
        if recipe.get('id') == recipe_id:
            return recipe
    return None

def get_meal_plan_entry_by_id(plan_id):
    """Retrieves a meal plan entry by its ID."""
    data = get_db_data()
    for entry in data['meal_plan']:
        if entry.get('id') == plan_id:
            return entry
    return None

def get_recipe_details_for_meal_plan(meal_entry):
    """Fetches recipe details for a given meal plan entry."""
    recipe = get_recipe_by_id(meal_entry['recipe_id'])
    if recipe:
        return {
            'id': meal_entry['id'],
            'plan_date': meal_entry['plan_date'],
            'recipe_id': meal_entry['recipe_id'],
            'name': recipe['name'],
            'cooking_time': recipe.get('cooking_time'),
            'category': recipe.get('category')
        }
    return None

# --- Flask CLI Command for Data Initialization ---
@click.command('init-data')
def init_data_command():
    """Initializes the data file with a default structure if it doesn't exist."""
    global _app_data
    if not os.path.exists(app.config['DATA_FILE']):
        _app_data = {"recipes": [], "meal_plan": []}
        save_data(_app_data)
        click.echo('Initialized the data file.')
    else:
        click.echo('Data file already exists.')

# This function registers the init_data_command with the app context.
def init_app(app):
    app.cli.add_command(init_data_command)

# --- Routes ---

@app.route('/')
def index():
    """Home page - shows a list of recent recipes."""
    data = get_db_data()
    # Sort recipes by creation date, most recent first, and take the top 5
    recipes = sorted(data['recipes'], key=lambda r: datetime.datetime.fromisoformat(r.get('created_at', datetime.datetime.now().isoformat())), reverse=True)[:5]
    return render_template('index.html', recipes=recipes)

@app.route('/recipes')
def list_recipes():
    """Lists all recipes."""
    data = get_db_data()
    recipes = sorted(data['recipes'], key=lambda r: r.get('name', '').lower())
    return render_template('list_recipes.html', recipes=recipes)

@app.route('/recipes/add', methods=('GET', 'POST'))
def add_recipe():
    """Adds a new recipe."""
    global _app_data, _next_recipe_id
    data = get_db_data()

    if request.method == 'POST':
        name = request.form['name'].strip()
        ingredients_input = request.form['ingredients'].strip()
        instructions = request.form['instructions'].strip()
        cooking_time_str = request.form['cooking_time'].strip()
        category = request.form['category'].strip()
        tags_input = request.form['tags'].strip()

        error = None

        if not name:
            error = 'Recipe name is required.'
        elif not ingredients_input:
            error = 'Ingredients are required.'
        elif not instructions:
            error = 'Instructions are required.'

        if error is not None:
            flash(error, 'danger')
        else:
            try:
                cooking_time = int(cooking_time_str) if cooking_time_str.isdigit() else None
                new_recipe = {
                    'id': _next_recipe_id,
                    'name': name,
                    'ingredients': format_list_output(parse_list_input(ingredients_input)),
                    'instructions': instructions,
                    'cooking_time': cooking_time,
                    'category': category if category else None,
                    'tags': parse_list_input(tags_input),
                    'created_at': datetime.datetime.now().isoformat()
                }
                _app_data['recipes'].append(new_recipe)
                save_data(_app_data)
                _next_recipe_id += 1
                flash(f'Recipe "{name}" added successfully!', 'success')
                return redirect(url_for('list_recipes'))
            except ValueError:
                flash('Invalid input for cooking time. Please enter a number.', 'danger')
            except Exception as e:
                flash(f'An error occurred: {e}', 'danger')

    return render_template('add_recipe.html')

@app.route('/recipes/<int:recipe_id>')
def view_recipe(recipe_id):
    """Displays a single recipe."""
    recipe = get_recipe_by_id(recipe_id)

    if recipe is None:
        flash('Recipe not found.', 'danger')
        return redirect(url_for('list_recipes'))

    # Convert stored comma-separated strings back to lists for display
    recipe['ingredients_list'] = recipe.get('ingredients').split(', ') if recipe.get('ingredients') else []
    recipe['tags_list'] = recipe.get('tags', []) # Assuming tags are already stored as lists from add/edit

    return render_template('view_recipe.html', recipe=recipe)

@app.route('/recipes/<int:recipe_id>/edit', methods=('GET', 'POST'))
def edit_recipe(recipe_id):
    """Edits an existing recipe."""
    global _app_data
    data = get_db_data()
    recipe = get_recipe_by_id(recipe_id)

    if recipe is None:
        flash('Recipe not found.', 'danger')
        return redirect(url_for('list_recipes'))

    if request.method == 'POST':
        name = request.form['name'].strip()
        ingredients_input = request.form['ingredients'].strip()
        instructions = request.form['instructions'].strip()
        cooking_time_str = request.form['cooking_time'].strip()
        category = request.form['category'].strip()
        tags_input = request.form['tags'].strip()

        error = None

        if not name:
            error = 'Recipe name is required.'
        elif not ingredients_input:
            error = 'Ingredients are required.'
        elif not instructions:
            error = 'Instructions are required.'

        if error is not None:
            flash(error, 'danger')
        else:
            try:
                cooking_time = int(cooking_time_str) if cooking_time_str.isdigit() else None
                recipe['name'] = name
                recipe['ingredients'] = format_list_output(parse_list_input(ingredients_input))
                recipe['instructions'] = instructions
                recipe['cooking_time'] = cooking_time
                recipe['category'] = category if category else None
                recipe['tags'] = parse_list_input(tags_input)

                save_data(_app_data)
                flash(f'Recipe "{name}" updated successfully!', 'success')
                return redirect(url_for('view_recipe', recipe_id=recipe_id))
            except ValueError:
                flash('Invalid input for cooking time. Please enter a number.', 'danger')
            except Exception as e:
                flash(f'An error occurred: {e}', 'danger')

    # For GET request, prepare initial data for the form
    # Ensure ingredients and tags are formatted for display in the input fields
    recipe_display = recipe.copy()
    recipe_display['ingredients'] = recipe.get('ingredients') # Already a string from DB
    recipe_display['tags'] = format_list_output(recipe.get('tags', [])) # Convert list to string

    return render_template('edit_recipe.html', recipe=recipe_display)

@app.route('/recipes/<int:recipe_id>/delete', methods=('POST',))
def delete_recipe(recipe_id):
    """Deletes a recipe."""
    global _app_data
    data = get_db_data()
    recipe = get_recipe_by_id(recipe_id)

    if recipe is None:
        flash('Recipe not found.', 'danger')
        return redirect(url_for('list_recipes'))

    try:
        # Remove recipe from the list
        _app_data['recipes'] = [r for r in _app_data['recipes'] if r.get('id') != recipe_id]
        # Also remove it from any meal plan entries
        _app_data['meal_plan'] = [mp for mp in _app_data['meal_plan'] if mp.get('recipe_id') != recipe_id]

        save_data(_app_data)
        flash(f'Recipe "{recipe["name"]}" deleted successfully!', 'success')
    except Exception as e:
        flash(f'An error occurred: {e}', 'danger')
    return redirect(url_for('list_recipes'))

@app.route('/search', methods=('GET',))
def search_recipes():
    """Searches recipes by name, ingredients, or tags."""
    query = request.args.get('q', '').strip()
    data = get_db_data()
    recipes = []

    if query:
        search_term_lower = query.lower()
        for recipe in data['recipes']:
            # Check if query matches name, ingredients, or tags (case-insensitive)
            name_match = search_term_lower in recipe.get('name', '').lower()
            ingredients_match = search_term_lower in recipe.get('ingredients', '').lower()
            tags_match = any(search_term_lower in tag.lower() for tag in recipe.get('tags', []))
            instructions_match = search_term_lower in recipe.get('instructions', '').lower()

            if name_match or ingredients_match or tags_match or instructions_match:
                recipes.append(recipe)
        
        if not recipes:
            flash(f'No recipes found matching "{query}".', 'info')
    else:
        flash('Please enter a search query.', 'warning')
        return redirect(url_for('list_recipes'))
    
    return render_template('search_results.html', recipes=recipes, query=query)

@app.route('/meal_plan')
def meal_plan():
    """Displays the weekly meal plan."""
    data = get_db_data()
    today = datetime.date.today()
    
    # Get all meal plan entries
    meal_entries_raw = data.get('meal_plan', [])
    
    # Enrich meal entries with recipe names
    meal_entries_with_details = []
    for entry in meal_entries_raw:
        recipe_details = get_recipe_details_for_meal_plan(entry)
        if recipe_details:
            meal_entries_with_details.append(recipe_details)
    
    # Group meals by day
    weekly_plan = {}
    for entry in meal_entries_with_details:
        date_str = entry['plan_date']
        if date_str not in weekly_plan:
            weekly_plan[date_str] = []
        weekly_plan[date_str].append(entry)
    
    # Generate a list of dates for the next 7 days, even if no meals are planned
    date_range = [(today + datetime.timedelta(days=i)) for i in range(7)]

    # Prepare data for rendering, ensuring all dates are present
    display_plan = {}
    for date_obj in date_range:
        date_str = date_obj.isoformat()
        display_plan[date_str] = weekly_plan.get(date_str, [])

    return render_template('meal_plan.html', weekly_plan=display_plan, today=today.isoformat())

@app.route('/meal_plan/add', methods=('GET', 'POST'))
def add_meal_to_plan():
    """Adds a recipe to a specific day in the meal plan."""
    global _app_data, _next_meal_plan_id
    data = get_db_data()
    
    recipes = sorted(data['recipes'], key=lambda r: r.get('name', '').lower())

    if request.method == 'POST':
        recipe_id = request.form.get('recipe_id', type=int)
        plan_date_str = request.form['plan_date'].strip()

        error = None
        if not recipe_id:
            error = 'Recipe is required.'
        if not plan_date_str:
            error = 'Date is required.'
        
        # Validate recipe_id
        if recipe_id and get_recipe_by_id(recipe_id) is None:
            error = 'Invalid recipe selected.'

        if error is not None:
            flash(error, 'danger')
        else:
            try:
                new_meal_plan_entry = {
                    'id': _next_meal_plan_id,
                    'recipe_id': recipe_id,
                    'plan_date': plan_date_str
                }
                _app_data['meal_plan'].append(new_meal_plan_entry)
                save_data(_app_data)
                _next_meal_plan_id += 1
                flash('Meal added to plan successfully!', 'success')
                return redirect(url_for('meal_plan'))
            except Exception as e:
                flash(f'An error occurred: {e}', 'danger')

    today_str = datetime.date.today().isoformat()
    return render_template('add_to_meal_plan.html', recipes=recipes, today_str=today_str)

@app.route('/meal_plan/delete/<int:plan_id>', methods=('POST',))
def delete_meal_from_plan(plan_id):
    """Removes a meal from the plan."""
    global _app_data
    data = get_db_data()
    meal_entry = get_meal_plan_entry_by_id(plan_id)

    if meal_entry is None:
        flash('Meal plan entry not found.', 'danger')
        return redirect(url_for('meal_plan'))

    try:
        recipe_name = "Unknown Recipe"
        recipe = get_recipe_by_id(meal_entry.get('recipe_id'))
        if recipe:
            recipe_name = recipe.get('name', recipe_name)

        _app_data['meal_plan'] = [mp for mp in _app_data['meal_plan'] if mp.get('id') != plan_id]
        save_data(_app_data)
        flash(f'"{recipe_name}" on {meal_entry["plan_date"]} removed from plan.', 'success')
    except Exception as e:
        flash(f'An error occurred: {e}', 'danger')
    return redirect(url_for('meal_plan'))

# --- Application Initialization ---
init_app(app)

# --- Main entry point ---
if __name__ == '__main__':
    # Ensure data file exists on startup if it doesn't
    if not os.path.exists(app.config['DATA_FILE']):
        init_data_command() # This will create the file with empty lists
        _app_data = load_data() # Reload to ensure global is updated
        _next_recipe_id = max([r.get('id', 0) for r in _app_data['recipes']], default=0) + 1
        _next_meal_plan_id = max([mp.get('id', 0) for mp in _app_data['meal_plan']], default=0) + 1
    
    app.run(debug=True) # debug=True is for development, set to False in production