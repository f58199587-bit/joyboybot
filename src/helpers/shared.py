import re

import Levenshtein


async def clean_category_name(category_name):
    cleaned = re.sub(r"[^\w\s]", "", category_name)  # Remove non-alphanumeric
    cleaned = re.sub(r"\s+", " ", cleaned)  # Remove extra spaces
    return cleaned.strip().lower()


async def find_closest_suggestion(query, visible_helpable, lang):
    all_modules = list(visible_helpable.keys())

    all_categories = list(set(data["strings"][lang]["category"] for data in visible_helpable.values()))
    category_clean_names = [await clean_category_name(cat) for cat in all_categories]

    module_matches = []
    for module_name in all_modules:
        ratio = Levenshtein.ratio(query, module_name.lower())
        if ratio >= 0.6:  # Adjust threshold as needed
            module_matches.append((module_name, ratio))

    category_matches = []
    for i, clean_name in enumerate(category_clean_names):
        ratio = Levenshtein.ratio(query, clean_name)
        if ratio >= 0.6:
            original_cat = all_categories[i]
            category_matches.append((original_cat, ratio))

    all_matches = module_matches + category_matches
    if not all_matches:
        return None

    best_match = max(all_matches, key=lambda x: x[1])
    return best_match[0]
