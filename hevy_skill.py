#!/usr/bin/env python3
"""
Hevy Workout Skill - Create and sync workout routines to Hevy App
Supports Chinese exercise names with automatic mapping to Hevy template IDs
"""

import os
import json
import re
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from hevy_client import HevyClient


# Complete Exercise Library - Chinese to Hevy Template ID mapping
EXERCISE_LIBRARY = {
    # Warmup
    "开合跳": "5E0DDACE",
    "高抬腿": "A0D8FA1B",
    "波比跳": "BB792A36",
    "原地慢跑": "5E0DDACE",
    "动态拉伸": "5E0DDACE",
    "跳跃": "56092DD1",  # Box Jump

    # Lower Body
    "深蹲": "38FC1AB9",
    "弓箭步": "B5D3A742",
    "保加利亚分腿蹲": "B5D3A742",
    "硬拉": "C6272009",
    "臀桥": "4F5866F8",
    "腿举": "47B9DF13",
    "腿弯举": "091737FA",
    "小腿提踵": "91237BDD",

    # Upper Body Push
    "卧推": "79D0BB3A",
    "上斜卧推": "3601968B",
    "下斜卧推": "DA0F0470",
    "肩推": "A69FF221",
    "俯卧撑": "10D76E8F",
    "臂屈伸": "6FCD7755",
    "哑铃飞鸟": "12017185",

    # Upper Body Pull
    "坐姿划船": "55E6546F",
    "引体向上": "29083183",
    "高位下拉": "8C331CD8",
    "哑铃划船": "23E92538",
    "面拉": "E8D86EE8",
    "杠铃划船": "55E6546F",

    # Core
    "平板支撑": "D8911FC4",
    "卷腹": "DCF3B31B",
    "举腿": "594450D2",
    "俄罗斯转体": "A2D838BD",
    "侧支撑": "BD0AD077",

    # Stretching
    "下犬式": "7DA843A3",
    "挂臂": "B9380898",
    "婴儿式": "7DA843A3",
    "站姿股四头肌拉伸": "BD0AD077",
    "坐姿腘绳肌拉伸": "D8911FC4",
}


@dataclass
class ExerciseSet:
    """Represents a single set in an exercise"""
    weight_kg: Optional[float] = None
    reps: Optional[int] = None
    duration_seconds: Optional[int] = None
    rest_seconds: int = 60
    set_type: str = "normal"  # normal, warmup, drop, failure


@dataclass
class Exercise:
    """Represents an exercise with multiple sets"""
    name: str  # Chinese name
    template_id: str
    sets: List[ExerciseSet]
    notes: str = ""
    side: str = ""  # left, right, or empty for bilateral


class WorkoutParser:
    """Parse Chinese workout descriptions into structured data"""

    @staticmethod
    def parse_exercise(text: str) -> tuple[str, Optional[float], Optional[int], Optional[int]]:
        """
        Parse exercise description like:
        - "深蹲40kg 3组"
        - "弓箭步30kg×3组"
        - "平板支撑 60秒"

        Returns: (exercise_name, weight_kg, sets, reps_or_duration)
        """
        # Extract weight (kg)
        weight_match = re.search(r'(\d+)\s*kg', text, re.IGNORECASE)
        weight = float(weight_match.group(1)) if weight_match else None

        # Extract sets (组)
        sets_match = re.search(r'(\d+)\s*组', text)
        sets = int(sets_match.group(1)) if sets_match else None

        # Extract reps
        reps_match = re.search(r'[×x]\s*(\d+)\s*(?:个|次)?', text)
        reps = int(reps_match.group(1)) if reps_match else None

        # Extract duration (seconds)
        duration_match = re.search(r'(\d+)\s*秒', text)
        duration = int(duration_match.group(1)) if duration_match else None

        # Extract exercise name (remove numbers, units, etc.)
        name = text
        name = re.sub(r'\d+\s*kg', '', name, flags=re.IGNORECASE)
        name = re.sub(r'\d+\s*组', '', name)
        name = re.sub(r'[×x]\s*\d+\s*(?:个|次)?', '', name)
        name = re.sub(r'[×x]', '', name)  # Remove any remaining ×
        name = re.sub(r'\d+\s*秒', '', name)
        name = re.sub(r'[()（）].*?[）)]', '', name)  # Remove notes in parentheses
        name = name.strip()

        return name, weight, sets, reps or duration

    @staticmethod
    def parse_workout(text: str) -> List[Exercise]:
        """Parse full workout description into list of exercises"""
        exercises = []
        lines = text.split('\n')

        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            # Check for side specification
            side = ""
            if "左侧" in line or "左腿" in line:
                side = "left"
                line = line.replace("左侧", "").replace("左腿", "")
            elif "右侧" in line or "右腿" in line:
                side = "right"
                line = line.replace("右侧", "").replace("右腿", "")

            name, weight, sets, reps = WorkoutParser.parse_exercise(line)

            if name and sets:
                template_id = EXERCISE_LIBRARY.get(name)
                if template_id:
                    exercise_sets = [ExerciseSet(
                        weight_kg=weight,
                        reps=reps,
                        duration_seconds=reps if reps and reps > 30 else None,  # Assume duration if > 30
                    ) for _ in range(sets)]

                    exercises.append(Exercise(
                        name=name,
                        template_id=template_id,
                        sets=exercise_sets,
                        side=side
                    ))

        return exercises


class HevyWorkoutSkill:
    """Main skill for creating workout routines in Hevy"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("HEVY_API_KEY")
        if not self.api_key:
            raise ValueError("Hevy API key required. Set HEVY_API_KEY or pass api_key parameter")
        self.client = HevyClient(self.api_key)

    def _get_user_exercises(self) -> Dict[str, str]:
        """Get user's custom exercises from existing routines"""
        try:
            routines = self.client.list_routines(page_size=50)
            user_exercises = {}

            for routine in routines.get("routines", []):
                for ex in routine.get("exercises", []):
                    # Could store exercise info here
                    pass

            return user_exercises
        except Exception:
            return {}

    def _add_warmup(self, exercises: List[Dict]) -> None:
        """Add warmup exercises to the list"""
        # 2 warmup exercises
        exercises.append({
            "exercise_template_id": "5E0DDACE",  # Aerobics
            "sets": [{"type": "warmup", "duration_seconds": 60}]
        })
        exercises.append({
            "exercise_template_id": "BB792A36",  # Burpees
            "sets": [{"type": "warmup", "reps": 10}]
        })

    def _add_stretching(self, exercises: List[Dict]) -> None:
        """Add stretching exercises to the list"""
        # 2 stretching exercises
        exercises.append({
            "exercise_template_id": "7DA843A3",  # Downward Dog
            "sets": [{"type": "normal", "duration_seconds": 30}]
        })
        exercises.append({
            "exercise_template_id": "B9380898",  # Dead Hang
            "sets": [{"type": "normal", "duration_seconds": 30}]
        })

    def create_routine(
        self,
        title: str,
        exercises: List[Exercise],
        include_warmup: bool = True,
        include_stretching: bool = True
    ) -> Dict[str, Any]:
        """
        Create a routine in Hevy

        Args:
            title: Routine title
            exercises: List of Exercise objects
            include_warmup: Whether to add warmup exercises
            include_stretching: Whether to add stretching exercises

        Returns:
            API response
        """
        hevy_exercises = []

        # Add warmup
        if include_warmup:
            self._add_warmup(hevy_exercises)

        # Add main exercises
        for ex in exercises:
            sets_data = []
            for s in ex.sets:
                set_data = {"type": "normal"}
                if s.weight_kg:
                    set_data["weight_kg"] = s.weight_kg
                if s.reps:
                    set_data["reps"] = s.reps
                if s.duration_seconds:
                    set_data["duration_seconds"] = s.duration_seconds
                sets_data.append(set_data)

            exercise_data = {
                "exercise_template_id": ex.template_id,
                "sets": sets_data
            }
            if ex.notes:
                exercise_data["notes"] = ex.notes
            if ex.side:
                exercise_data["notes"] = f"{ex.side}" if not ex.notes else f"{ex.notes} {ex.side}"

            hevy_exercises.append(exercise_data)

        # Add stretching
        if include_stretching:
            self._add_stretching(hevy_exercises)

        routine_data = {
            "routine": {
                "title": title,
                "folder_id": None,
                "exercises": hevy_exercises
            }
        }

        response = self.client.create_routine(routine_data)
        return response

    def create_from_description(
        self,
        title: str,
        description: str,
        include_warmup: bool = True,
        include_stretching: bool = True
    ) -> Dict[str, Any]:
        """
        Create a routine from natural language description

        Example:
            "深蹲40kg×3组，弓箭步30kg×3组，坐姿划船40kg×3组"
        """
        exercises = WorkoutParser.parse_workout(description)
        return self.create_routine(title, exercises, include_warmup, include_stretching)

    def verify_routine(self, routine_id: str) -> bool:
        """Verify a routine was created successfully"""
        try:
            routines = self.client.list_routines(page_size=20)
            # Handle both list and dict response formats
            routine_list = routines if isinstance(routines, list) else routines.get("routines", [])

            for r in routine_list:
                if r.get("id") == routine_id:
                    print(f"✅ Found routine: {r.get('title')}")
                    print(f"   Exercises: {len(r.get('exercises', []))}")
                    for i, ex in enumerate(r.get('exercises', []), 1):
                        sets_count = len(ex.get('sets', []))
                        print(f"     {i}. {ex.get('title')} ({sets_count}组)")
                    return True
            return False
        except Exception as e:
            print(f"❌ Verification failed: {e}")
            return False


def main():
    """CLI interface for the skill"""
    import argparse

    parser = argparse.ArgumentParser(description="Hevy Workout Skill")
    parser.add_argument("--api-key", help="Hevy API key")
    parser.add_argument("--title", default="训练计划", help="Routine title")
    parser.add_argument("--description", help="Workout description in Chinese")
    parser.add_argument("--no-warmup", action="store_true", help="Skip warmup")
    parser.add_argument("--no-stretch", action="store_true", help="Skip stretching")
    parser.add_argument("--verify", help="Verify a routine by ID")

    args = parser.parse_args()

    try:
        skill = HevyWorkoutSkill(args.api_key)

        if args.verify:
            skill.verify_routine(args.verify)
        elif args.description:
            result = skill.create_from_description(
                args.title,
                args.description,
                include_warmup=not args.no_warmup,
                include_stretching=not args.no_stretch
            )

            # Handle response format: {"routine": [...]}
            if "routine" in result:
                routine_list = result["routine"]
                if isinstance(routine_list, list) and len(routine_list) > 0:
                    routine_id = routine_list[0].get("id")
                    print(f"✅ Routine created: {routine_id}")
                    skill.verify_routine(routine_id)
                elif isinstance(routine_list, dict):
                    routine_id = routine_list.get("id")
                    print(f"✅ Routine created: {routine_id}")
                    skill.verify_routine(routine_id)
        else:
            # Read from stdin
            description = input("Enter workout description: ")
            result = skill.create_from_description(args.title, description)

            if "routine" in result:
                routine_list = result["routine"]
                if isinstance(routine_list, list) and len(routine_list) > 0:
                    routine_id = routine_list[0].get("id")
                    print(f"✅ Routine created: {routine_id}")
                    skill.verify_routine(routine_id)
                elif isinstance(routine_list, dict):
                    routine_id = routine_list.get("id")
                    print(f"✅ Routine created: {routine_id}")
                    skill.verify_routine(routine_id)

    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()
