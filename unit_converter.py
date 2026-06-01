"""
This module provides a simple unit conversion utility.
"""

# Define conversion factors for common units.
# This dictionary can be extended to include more units and types.
CONVERSION_FACTORS = {
    "volume": {
        "ml": {"l": 0.001, "dl": 0.01, "cl": 0.1, "ml": 1},
        "l": {"ml": 1000, "dl": 10, "cl": 100, "l": 1},
        "dl": {"ml": 100, "l": 0.1, "cl": 10, "dl": 1},
        "cl": {"ml": 10, "l": 0.01, "dl": 0.1, "cl": 1},
        "cup": {"ml": 236.588, "tbsp": 16, "tsp": 48},
        "tbsp": {"ml": 14.7868, "cup": 0.0625, "tsp": 3},
        "tsp": {"ml": 4.92892, "cup": 0.0208333, "tbsp": 0.333333},
        "oz": {"ml": 29.5735},
        "pint": {"ml": 473.176},
        "quart": {"ml": 946.353},
        "gallon": {"ml": 3785.41},
    },
    "weight": {
        "g": {"kg": 0.001, "g": 1, "mg": 1000, "lb": 0.00220462, "oz": 0.035274},
        "kg": {"g": 1000, "mg": 1000000, "lb": 2.20462, "oz": 35.274},
        "mg": {"g": 0.001, "kg": 0.000001, "lb": 0.00000220462, "oz": 0.000035274},
        "lb": {"g": 453.592, "kg": 0.453592, "mg": 453592, "oz": 16},
        "oz": {"g": 28.3495, "kg": 0.0283495, "mg": 28349.5, "lb": 0.0625},
    },
    "temperature": {
        "celsius": {"fahrenheit": lambda c: (c * 9/5) + 32, "kelvin": lambda c: c + 273.15},
        "fahrenheit": {"celsius": lambda f: (f - 32) * 5/9, "kelvin": lambda f: ((f - 32) * 5/9) + 273.15},
        "kelvin": {"celsius": lambda k: k - 273.15, "fahrenheit": lambda k: ((k - 273.15) * 9/5) + 32},
    }
}

def convert_unit(value, from_unit, to_unit, unit_type=None):
    """
    Converts a value from one unit to another.

    Args:
        value (float): The numerical value to convert.
        from_unit (str): The unit to convert from (e.g., "ml", "kg", "celsius").
        to_unit (str): The unit to convert to (e.g., "l", "lb", "fahrenheit").
        unit_type (str, optional): The type of unit (e.g., "volume", "weight", "temperature").
                                   If not provided, the function will try to infer it.

    Returns:
        float: The converted value.

    Raises:
        ValueError: If the units are unknown, of incompatible types, or if conversion
                    is not possible.
        TypeError: If the input value is not a number.
    """
    if not isinstance(value, (int, float)):
        raise TypeError("Input value must be a number.")

    from_unit = from_unit.lower()
    to_unit = to_unit.lower()

    if unit_type is None:
        # Attempt to infer unit type
        found_type = None
        for type_key, conversions in CONVERSION_FACTORS.items():
            if from_unit in conversions and to_unit in conversions:
                found_type = type_key
                break
            elif from_unit in conversions:
                # Check if to_unit can be converted from from_unit's type
                if to_unit in CONVERSION_FACTORS.get(type_key, {}):
                    found_type = type_key
                    break
        if found_type is None:
            raise ValueError(f"Could not infer unit type for '{from_unit}' to '{to_unit}'. "
                             "Please specify unit_type (e.g., 'volume', 'weight', 'temperature').")
        unit_type = found_type

    if unit_type not in CONVERSION_FACTORS:
        raise ValueError(f"Unknown unit type: '{unit_type}'. Supported types are: {list(CONVERSION_FACTORS.keys())}")

    conversions = CONVERSION_FACTORS[unit_type]

    if from_unit not in conversions:
        raise ValueError(f"Unknown '{unit_type}' unit: '{from_unit}'. Supported units for this type are: {list(conversions.keys())}")
    if to_unit not in conversions:
        raise ValueError(f"Unknown '{unit_type}' unit: '{to_unit}'. Supported units for this type are: {list(conversions.keys())}")

    if from_unit == to_unit:
        return value

    conversion_rule = conversions[from_unit].get(to_unit)

    if callable(conversion_rule):
        # For temperature, conversion is a function
        return conversion_rule(value)
    elif isinstance(conversion_rule, (int, float)):
        # For volume and weight, conversion is a direct factor
        return value * conversion_rule
    else:
        # Handle multi-step conversions if necessary (e.g., ml -> cup -> liter)
        # For now, we assume direct conversions or specific functions exist.
        # If a direct conversion doesn't exist, we might need to convert to a base unit first.
        # Example: Convert ml to tbsp requires ml -> cup -> tbsp or ml -> oz -> tbsp etc.
        # For simplicity in this example, we'll raise an error if no direct conversion is found.
        raise ValueError(f"Direct conversion from '{from_unit}' to '{to_unit}' of type '{unit_type}' is not defined. "
                         "Consider converting to an intermediate unit first, or extend CONVERSION_FACTORS.")

if __name__ == '__main__':
    # Example Usage
    try:
        # Volume conversions
        print(f"1000 ml to l: {convert_unit(1000, 'ml', 'l', 'volume')}")
        print(f"2 cups to ml: {convert_unit(2, 'cup', 'ml', 'volume')}")
        print(f"3 tbsp to tsp: {convert_unit(3, 'tbsp', 'tsp', 'volume')}")
        print(f"500 ml to cup: {convert_unit(500, 'ml', 'cup', 'volume')}") # Demonstrates inference if not specified correctly

        # Weight conversions
        print(f"2 kg to g: {convert_unit(2, 'kg', 'g', 'weight')}")
        print(f"1 lb to oz: {convert_unit(1, 'lb', 'oz', 'weight')}")
        print(f"500 g to lb: {convert_unit(500, 'g', 'lb', 'weight')}")

        # Temperature conversions
        print(f"0 Celsius to Fahrenheit: {convert_unit(0, 'celsius', 'fahrenheit', 'temperature')}")
        print(f"100 Celsius to Kelvin: {convert_unit(100, 'celsius', 'kelvin', 'temperature')}")
        print(f"212 Fahrenheit to Celsius: {convert_unit(212, 'fahrenheit', 'celsius', 'temperature')}")
        print(f"32 Fahrenheit to Kelvin: {convert_unit(32, 'fahrenheit', 'kelvin', 'temperature')}")
        print(f"273.15 Kelvin to Celsius: {convert_unit(273.15, 'kelvin', 'celsius', 'temperature')}")
        print(f"373.15 Kelvin to Fahrenheit: {convert_unit(373.15, 'kelvin', 'fahrenheit', 'temperature')}")

        # Example of inferring unit type
        print(f"10 ml to l (inferred type): {convert_unit(10, 'ml', 'l')}")
        print(f"500 g to kg (inferred type): {convert_unit(500, 'g', 'kg')}")
        print(f"100 C to F (inferred type): {convert_unit(100, 'celsius', 'fahrenheit')}")


        # Example of error handling
        # print(f"10 miles to km: {convert_unit(10, 'miles', 'km')}") # Will raise ValueError (unknown unit type)
        # print(f"10 cups to kg: {convert_unit(10, 'cups', 'kg')}") # Will raise ValueError (incompatible types)
        # print(f"'abc' ml to l: {convert_unit('abc', 'ml', 'l')}") # Will raise TypeError

    except (ValueError, TypeError) as e:
        print(f"Error: {e}")