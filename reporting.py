import datetime
from typing import Dict, List, Optional

# Assuming MealPlannerService and RecipeService are defined elsewhere and do not rely on external libraries.
# For example, they might be simple classes that store data in memory or interact with a database
# without using pip-installed libraries for that interaction.

# Placeholder for RecipeService and MealPlannerService definitions if they are not provided
# In a real scenario, these would be actual classes.
class RecipeService:
    def get_recipe_by_id(self, recipe_id: str) -> Optional[Dict]:
        # This is a placeholder. Replace with actual implementation.
        # Example: return {"id": recipe_id, "title": "Sample Recipe", "ingredients": [{"name": "Water", "quantity": "1 cup"}]}
        return None

    def get_recipes_by_tag(self, tag: str) -> List[Dict]:
        # This is a placeholder. Replace with actual implementation.
        return []

    def get_all_recipes(self) -> List[Dict]:
        # This is a placeholder. Replace with actual implementation.
        return []

class MealPlannerService:
    def get_meal_plan_by_date_range(self, start_date: datetime.date, end_date: datetime.date) -> Dict[datetime.date, Optional[Dict]]:
        # This is a placeholder. Replace with actual implementation.
        # Example: return {start_date: {"recipe_id": "123"}}
        return {}


class ReportingService:
    """
    Provides functionality for generating reports and summaries related to recipes and meal plans.
    """

    def __init__(
        self, recipe_service: RecipeService, meal_planner_service: MealPlannerService
    ):
        """
        Initializes the ReportingService.

        Args:
            recipe_service: An instance of RecipeService for accessing recipe data.
            meal_planner_service: An instance of MealPlannerService for accessing meal plan data.
        """
        self.recipe_service = recipe_service
        self.meal_planner_service = meal_planner_service

    def generate_weekly_meal_plan_report(
        self, start_date: datetime.date
    ) -> Dict[str, Optional[Dict]]:
        """
        Generates a report of the weekly meal plan starting from the given date.

        Args:
            start_date: The starting date of the week for which to generate the report.

        Returns:
            A dictionary where keys are days of the week (e.g., "Monday", "Tuesday")
            and values are either None (if no recipe is planned) or a dictionary
            representing the recipe.
        """
        end_date = start_date + datetime.timedelta(days=6)
        weekly_plan = self.meal_planner_service.get_meal_plan_by_date_range(
            start_date, end_date
        )

        report = {}
        days_of_week = [
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday",
        ]

        current_date = start_date
        for day_name in days_of_week:
            recipe_for_day = weekly_plan.get(current_date)
            if recipe_for_day:
                # Fetch full recipe details if available in the plan
                full_recipe = self.recipe_service.get_recipe_by_id(recipe_for_day["recipe_id"])
                if full_recipe:
                    report[day_name] = full_recipe
                else:
                    # Fallback if recipe details are missing but plan entry exists
                    report[day_name] = {"id": recipe_for_day["recipe_id"], "title": "Unknown Recipe"}
            else:
                report[day_name] = None
            current_date += datetime.timedelta(days=1)

        return report

    def get_recipes_by_tag_summary(self, tag: str) -> List[Dict]:
        """
        Retrieves a summary of all recipes associated with a given tag.

        Args:
            tag: The tag to filter recipes by.

        Returns:
            A list of dictionaries, where each dictionary represents a recipe
            and contains its ID and title.
        """
        recipes = self.recipe_service.get_recipes_by_tag(tag)
        return [{"id": r.get("id"), "title": r.get("title")} for r in recipes if r.get("id") and r.get("title")]

    def get_all_recipes_summary(self) -> List[Dict]:
        """
        Retrieves a summary of all available recipes.

        Returns:
            A list of dictionaries, where each dictionary represents a recipe
            and contains its ID and title.
        """
        recipes = self.recipe_service.get_all_recipes()
        return [{"id": r.get("id"), "title": r.get("title")} for r in recipes if r.get("id") and r.get("title")]

    def generate_grocery_list_for_week(self, start_date: datetime.date) -> Dict[str, str]:
        """
        Generates a consolidated grocery list of ingredients for a given week's meal plan.

        Args:
            start_date: The starting date of the week.

        Returns:
            A dictionary where keys are ingredient names and values are strings
            representing the total quantities or a comma-separated list of quantities.
        """
        end_date = start_date + datetime.timedelta(days=6)
        weekly_plan = self.meal_planner_service.get_meal_plan_by_date_range(
            start_date, end_date
        )

        grocery_list_numeric: Dict[str, float] = {}
        grocery_list_non_numeric: Dict[str, List[str]] = {}

        for date, plan_entry in weekly_plan.items():
            if plan_entry and "recipe_id" in plan_entry:
                recipe = self.recipe_service.get_recipe_by_id(plan_entry["recipe_id"])
                if recipe and "ingredients" in recipe:
                    for ingredient_data in recipe["ingredients"]:
                        name = ingredient_data.get("name")
                        quantity_str = ingredient_data.get("quantity")

                        if not name:
                            continue

                        if not quantity_str:
                            # If quantity is missing, treat it as a non-summable item
                            if name not in grocery_list_non_numeric:
                                grocery_list_non_numeric[name] = []
                            grocery_list_non_numeric[name].append("N/A")
                            continue

                        try:
                            # Attempt to convert to float for summing
                            quantity = float(quantity_str)
                            grocery_list_numeric[name] = grocery_list_numeric.get(name, 0.0) + quantity
                        except (ValueError, TypeError):
                            # Handle cases where quantity is not a simple number
                            if name not in grocery_list_non_numeric:
                                grocery_list_non_numeric[name] = []
                            grocery_list_non_numeric[name].append(quantity_str)

        # Combine summable and non-summable items for the final report
        final_grocery_list: Dict[str, str] = {}

        # Add numeric items, formatted
        for item, total_quantity in grocery_list_numeric.items():
            final_grocery_list[item] = f"{total_quantity:.2f}" # Format to 2 decimal places

        # Add non-numeric items, combining with existing entries if necessary
        for item, quantities in grocery_list_non_numeric.items():
            combined_quantities_list = quantities
            if item in final_grocery_list:
                # If the item was also numeric, prepend its formatted quantity
                combined_quantities_list.insert(0, final_grocery_list[item])

            final_grocery_list[item] = ", ".join(combined_quantities_list)

        return final_grocery_list