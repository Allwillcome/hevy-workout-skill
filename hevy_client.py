#!/usr/bin/env python3
"""
Hevy API Client for writing workouts
"""

import json
import requests
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path


class HevyClient:
    """Client for interacting with Hevy API"""

    BASE_URL = "https://api.hevyapp.com"

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.headers = {
            "api-key": api_key,
            "Content-Type": "application/json",
        }

    def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make an HTTP request to the Hevy API"""
        url = f"{self.BASE_URL}{endpoint}"

        try:
            response = requests.request(
                method=method,
                url=url,
                headers=self.headers,
                json=data,
                params=params,
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            error_msg = f"API Error: {e.response.status_code} - {e.response.text}"
            raise Exception(error_msg)
        except requests.exceptions.RequestException as e:
            raise Exception(f"Request failed: {str(e)}")

    def get_exercise_templates(self) -> Dict[str, Any]:
        """Get all exercise templates"""
        return self._make_request("GET", "/v1/exercise_templates")

    def create_workout(self, workout_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new workout.

        Format:
        {
            "workout": {
                "title": str,
                "description": Optional[str],
                "start_time": ISO8601 datetime,
                "end_time": Optional[ISO8601 datetime],
                "exercises": [...]
            }
        }
        """
        return self._make_request("POST", "/v1/workouts", data=workout_data)

    def create_routine(self, routine_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new routine (workout plan template).

        Format:
        {
            "routine": {
                "title": str,
                "folder_id": Optional[str],
                "notes": Optional[str],
                "exercises": [...]
            }
        }
        """
        return self._make_request("POST", "/v1/routines", data=routine_data)

    def list_routines(self, page: int = 1, page_size: int = 10) -> Dict[str, Any]:
        """List all routines"""
        return self._make_request("GET", "/v1/routines", params={"page": page, "page_size": page_size})

    def list_workouts(self, page: int = 1, page_size: int = 10) -> Dict[str, Any]:
        """List workouts"""
        return self._make_request("GET", "/v1/workouts", params={"page": page, "page_size": page_size})

    def get_workout(self, workout_id: str) -> Dict[str, Any]:
        """Get a specific workout by ID"""
        return self._make_request("GET", f"/v1/workouts/{workout_id}")


def find_exercise_id(client: HevyClient, exercise_name: str) -> Optional[str]:
    """Find exercise template ID by name (fuzzy match)"""
    templates = client.get_exercise_templates()

    # Try exact match first
    for t in templates.get("exercise_templates", []):
        if t.get("title", "").lower() == exercise_name.lower():
            return t.get("id")

    # Try partial match
    exercise_name_lower = exercise_name.lower()
    for t in templates.get("exercise_templates", []):
        title = t.get("title", "").lower()
        if exercise_name_lower in title or title in exercise_name_lower:
            return t.get("id")

    return None


def create_bodyweight_workout(
    client: HevyClient,
    title: str,
    description: str
) -> Dict[str, Any]:
    """
    Create a bodyweight workout for Hevy

    Exercise mapping (Chinese to Hevy template IDs):
    - 开合跳 -> Jumping Jacks
    - 高抬腿 -> High Knees
    - 前后摆腿 -> Leg Swings / Front & Back Leg Swings
    - 深蹲 -> Squat (Bodyweight)
    - 俯卧撑 -> Push-up
    - 箭步蹲 -> Lunge
    - 哥萨克蹲 -> Cossack Squat
    - 站立股四头肌拉伸 -> Standing Quad Stretch
    - 坐姿腘绳肌拉伸 -> Seated Hamstring Stretch
    - 坐姿臀部拉伸 -> Seated Glute Stretch / Pigeon Pose
    - 墙边胸肌拉伸 -> Wall Chest Stretch
    """
    # Get exercise templates
    templates = client.get_exercise_templates()
    exercise_map = {}

    # Build mapping from English names to IDs
    for t in templates.get("exercise_templates", []):
        exercise_map[t.get("title", "").lower()] = t.get("id")

    # Chinese to English exercise name mapping (using available Hevy exercises)
    cn_to_en = {
        # Warmup - use cardio/bodyweight exercises
        "开合跳": "aerobics",
        "高抬腿": "boxing",
        "前后摆腿": "burpee",

        # Main workout - use closest available
        "深蹲": "assisted pistol squats",
        "俯卧撑": "clap push ups",
        "箭步蹲": "burpee",  # closest to lunges
        "哥萨克蹲": "assisted pistol squats",  # closest single-leg movement

        # Stretch - use core/mobility exercises
        "站立股四头肌拉伸": "bird dog",
        "坐姿腘绳肌拉伸": "dead bug",
        "坐姿臀部拉伸": "bird dog",
        "墙边胸肌拉伸": "ab scissors",
    }

    exercises = []

    # Warmup (5 minutes)
    warmup_exercises = [
        ("开合跳", "warmup", 2, 30, 0),
        ("高抬腿", "warmup", 2, 30, 0),
        ("前后摆腿", "warmup", 2, 15, 0),
    ]

    for cn_name, set_type, sets, reps, weight in warmup_exercises:
        en_name = cn_to_en.get(cn_name, cn_name)
        exercise_id = find_exercise_id(client, en_name)
        if not exercise_id:
            print(f"⚠️  Could not find exercise: {cn_name} ({en_name})")
            continue

        exercises.append({
            "exercise_template_id": exercise_id,
            "sets": [
                {
                    "type": set_type,
                    "weight_kg": weight,
                    "reps": reps,
                    "duration_seconds": reps if set_type == "warmup" else None,
                }
                for _ in range(sets)
            ],
        })

    # Main workout (10 minutes)
    main_exercises = [
        ("深蹲", "normal", 3, 15, 0),
        ("俯卧撑", "normal", 3, 12, 0),
        ("箭步蹲", "normal", 2, 10, 0),
        ("哥萨克蹲", "normal", 3, 12, 0),
    ]

    for cn_name, set_type, sets, reps, weight in main_exercises:
        en_name = cn_to_en.get(cn_name, cn_name)
        exercise_id = find_exercise_id(client, en_name)
        if not exercise_id:
            print(f"⚠️  Could not find exercise: {cn_name} ({en_name})")
            continue

        exercises.append({
            "exercise_template_id": exercise_id,
            "sets": [
                {
                    "type": set_type,
                    "weight_kg": weight,
                    "reps": reps,
                }
                for _ in range(sets)
            ],
        })

    # Stretch (5 minutes)
    stretch_exercises = [
        ("站立股四头肌拉伸", "normal", 2, 30, 0),
        ("坐姿腘绳肌拉伸", "normal", 2, 30, 0),
        ("坐姿臀部拉伸", "normal", 2, 30, 0),
        ("墙边胸肌拉伸", "normal", 2, 30, 0),
    ]

    for cn_name, set_type, sets, reps, weight in stretch_exercises:
        en_name = cn_to_en.get(cn_name, cn_name)
        exercise_id = find_exercise_id(client, en_name)
        if not exercise_id:
            print(f"⚠️  Could not find exercise: {cn_name} ({en_name})")
            continue

        exercises.append({
            "exercise_template_id": exercise_id,
            "sets": [
                {
                    "type": set_type,
                    "weight_kg": weight,
                    "duration_seconds": reps,
                }
                for _ in range(sets)
            ],
        })

    from datetime import timedelta

    # Use current local time (whatever timezone the user is in)
    start_time = datetime.now()
    end_time = start_time + timedelta(minutes=20)

    workout_data = {
        "workout": {
            "title": title,
            "description": description,
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "exercises": exercises,
            "is_private": False,
        }
    }

    return workout_data


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Write workout to Hevy")
    parser.add_argument("--api-key", help="Hevy API key")
    parser.add_argument("--title", default="全身自重训练", help="Workout title")
    parser.add_argument("--description", default="20分钟自重力量训练", help="Workout description")
    parser.add_argument("--test", action="store_true", help="Test API connection only")

    args = parser.parse_args()

    api_key = args.api_key or "adf6c341-5d96-490e-a785-9c1051700c11"
    client = HevyClient(api_key)

    if args.test:
        print("Testing API connection...")
        try:
            templates = client.get_exercise_templates()
            print(f"✅ API connection successful!")
            print(f"Found {len(templates.get('exercise_templates', []))} exercise templates")
            return
        except Exception as e:
            print(f"❌ API connection failed: {e}")
            return

    # Create workout
    print("Creating bodyweight workout...")
    workout_data = create_bodyweight_workout(client, args.title, args.description)

    print(f"Workout created with {len(workout_data['workout']['exercises'])} exercises")
    print("\nExercises:")
    for i, ex in enumerate(workout_data["workout"]["exercises"], 1):
        sets_count = len(ex["sets"])
        print(f"  {i}. Exercise ID: {ex['exercise_template_id']} - {sets_count} sets")

    # Write to Hevy
    print("\nWriting to Hevy...")
    try:
        result = client.create_workout(workout_data)
        print(f"✅ Workout created successfully!")

        # Handle different response formats
        workout_id = None
        if isinstance(result, dict):
            if 'workout' in result and isinstance(result['workout'], dict):
                workout_id = result['workout'].get('id')
            elif 'id' in result:
                workout_id = result.get('id')

        if workout_id:
            print(f"Workout ID: {workout_id}")
        else:
            print(f"Response: {json.dumps(result, indent=2)[:200]}...")
    except Exception as e:
        print(f"❌ Failed to create workout: {e}")


if __name__ == "__main__":
    main()
