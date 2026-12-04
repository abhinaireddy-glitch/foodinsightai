
import re


MEAT_PATTERN = re.compile(
    r"\b(chickens?|turkey|duck|pork|beef|"
    r"mutton|lamb|bacon|ham|sausages?|"
    r"steaks?|veal|venison|fish|salmon|"
    r"tuna|cod|anchov(?:y|ies)|sardines?|"
    r"shrimp|prawns?|crab|lobster|"
    r"oysters?|mussels?|gelatin|gelatine|lard|"
    r"pepperoni|salami|meatballs?|meat|"
    r"worcestershire|oyster sauce|"
    r"bonito|fish sauce|"
    r"ribs?|ribeye|sirloin|tenderloin|"
    r"brisket|pancetta|prosciutto|"
    r"pepperettes?|chorizo|"
    r"ground chuck|ground round|"
    r"scallops?|squid|octopus|"
    r"clams?|halibut|tilapia|trout|"
    r"mackerel|haddock|"
    r"pepperoni|suet|"
    r"chicken stock|beef stock|"
    r"chicken broth|beef broth)\b",
    re.IGNORECASE
)

EGG_PATTERN = re.compile(
    r"\b(eggs?|mayonnaise|albumen|albumin)\b",
    re.IGNORECASE
)

DAIRY_PATTERN = re.compile(
    r"\b(milk|cheese|butter|cream|"
    r"yogurt|yoghurt|paneer|ghee|"
    r"whey|casein|curd|dairy)\b",
    re.IGNORECASE
)


def resolve_diet(query, preference="Not specified"):

    text = f"{query} {preference}".lower()

    text = re.sub(
        r"\bnon[- ]?vegetarian\b",
        "nonveg",
        text
    )

    if re.search(r"\bvegan\b", text):
        return "Vegan"

    if re.search(r"\b(vegetarian|veg)\b", text):
        return "Vegetarian"

    return preference


def matches_diet(recipe, preference):

    preference = preference.strip().lower()

    if preference not in ("vegetarian", "vegan"):
        return True

    ingredients = recipe.get("ingredients")

    if not ingredients:
        return False

    text = " ".join(
        str(recipe.get(field) or "")
        for field in (
            "name",
            "ingredients",
            "instructions",
            "description"
        )
    )

    if MEAT_PATTERN.search(text):
        return False

    if EGG_PATTERN.search(text):
        return False

    if preference == "vegan":

        if DAIRY_PATTERN.search(text):
            return False

        if re.search(r"\bhoney\b", text, re.IGNORECASE):
            return False

    return True
