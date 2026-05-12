#!/usr/bin/env python3
"""
Fetch exercises from wger API and merge with existing action library
"""

import json
import requests
from pathlib import Path
from typing import Dict, List

# wger API endpoints
WGER_BASE = "https://wger.de"
EXERCISEINFO_API = f"{WGER_BASE}/api/v2/exerciseinfo/"
CATEGORY_API = f"{WGER_BASE}/api/v2/exercisecategory/"

# Category mapping from wger IDs to our library keys
CATEGORY_MAP = {
    "Abs": "core",
    "Arms": "arms",
    "Back": "back",
    "Calves": "legs",
    "Cardio": "cardio",
    "Chest": "chest",
    "Legs": "legs",
    "Shoulders": "shoulders",
}

# Chinese category names for display
CATEGORY_NAMES_ZH = {
    "core": "核心",
    "arms": "手臂",
    "back": "背部",
    "legs": "腿部",
    "cardio": "有氧",
    "chest": "胸部",
    "shoulders": "肩部",
}


def fetch_all_exercises() -> List[Dict]:
    """Fetch all exercises from wger API with pagination"""
    exercises = []
    url = EXERCISEINFO_API
    language_id = 2  # English

    while url:
        print(f"Fetching: {url}")
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()

        for exercise in data.get("results", []):
            # Get English translation
            en_name = None
            for trans in exercise.get("translations", []):
                if trans.get("language") == language_id:
                    en_name = trans.get("name")
                    break

            if en_name:
                category_name = exercise.get("category", {}).get("name", "")
                exercises.append({
                    "name": en_name,
                    "category": category_name,
                    "equipment": [e.get("name") for e in exercise.get("equipment", [])],
                    "muscles": exercise.get("muscles", []),
                    "muscles_secondary": exercise.get("muscles_secondary", []),
                })

        url = data.get("next")
        if url and not url.startswith("http"):
            url = WGER_BASE + url

    print(f"Fetched {len(exercises)} exercises")
    return exercises


def load_existing_library() -> Dict:
    """Load existing Chinese action library"""
    lib_path = Path(__file__).parent / "action_library.json"
    with open(lib_path) as f:
        return json.load(f)


def save_library(library: Dict):
    """Save action library to JSON file"""
    lib_path = Path(__file__).parent / "action_library.json"
    with open(lib_path, "w", encoding="utf-8") as f:
        json.dump(library, f, ensure_ascii=False, indent=2)


def merge_exercises(existing_lib: Dict, wger_exercises: List[Dict]) -> Dict:
    """Merge wger exercises with existing library"""
    # Create a set of existing Chinese exercise names
    existing_exercises = set()
    for category_data in existing_lib.values():
        if isinstance(category_data, dict) and "actions" in category_data:
            existing_exercises.update(category_data["actions"])

    # Add new exercises from wger
    new_count = 0
    for exercise in wger_exercises:
        category_key = CATEGORY_MAP.get(exercise["category"])
        if not category_key:
            continue

        exercise_name = exercise["name"]
        if exercise_name not in existing_exercises:
            if category_key not in existing_lib:
                existing_lib[category_key] = {
                    "name": CATEGORY_NAMES_ZH.get(category_key, category_key),
                    "actions": []
                }
            existing_lib[category_key]["actions"].append(exercise_name)
            existing_exercises.add(exercise_name)
            new_count += 1

    print(f"Added {new_count} new exercises from wger")
    return existing_lib


def main():
    # Fetch exercises from wger
    wger_exercises = fetch_all_exercises()

    # Load existing library
    existing_lib = load_existing_library()

    # Merge
    merged_lib = merge_exercises(existing_lib, wger_exercises)

    # Save
    save_library(merged_lib)
    print("Updated action_library.json")


if __name__ == "__main__":
    main()
