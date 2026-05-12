---
name: hevy-workout
description: Create and sync workout routines to Hevy fitness app with Chinese exercise name support
---

# Hevy Workout Skill

Create and sync workout routines to Hevy App with automatic Chinese-to-English exercise mapping.

## Prerequisites

- Hevy API Key stored in environment variable `HEVY_API_KEY` or provided by user
- Hevy account with the app installed

## Exercise Library

### Warmup Exercises
| Chinese | English | Template ID |
|---------|---------|-------------|
| 开合跳 | Jumping Jacks | 5E0DDACE (Aerobics) |
| 高抬腿 | High Knees | A0D8FA1B (Boxing) |
| 波比跳 | Burpees | BB792A36 |
| 原地慢跑 | Jogging in place | 5E0DDACE |
| 动态拉伸 | Dynamic Stretching | 5E0DDACE |

### Strength Exercises - Lower Body
| Chinese | English | Template ID |
|---------|---------|-------------|
| 深蹲 | Squat | 38FC1AB9 (Box Squat Barbell) |
| 弓箭步 | Lunge | B5D3A742 (Bulgarian Split Squat) |
| 保加利亚分腿蹲 | Bulgarian Split Squat | B5D3A742 |
| 硬拉 | Deadlift | C6272009 (Deadlift Barbell) |
| 臀桥 | Glute Bridge | 4F5866F8 (Back Extension) |
| 腿举 | Leg Press | 47B9DF13 (Calf Extension Machine) |

### Strength Exercises - Upper Body Push
| Chinese | English | Template ID |
|---------|---------|-------------|
| 卧推 | Bench Press | 79D0BB3A (Bench Press Barbell) |
| 上斜卧推 | Incline Bench Press | 3601968B (Bench Press Dumbbell) |
| 肩推 | Shoulder Press | A69FF221 (Arnold Press Dumbbell) |
| 俯卧撑 | Push-up | 10D76E8F (Clap Push Ups) |
| 臂屈伸 | Dip | 6FCD7755 (Chest Dip) |

### Strength Exercises - Upper Body Pull
| Chinese | English | Template ID |
|---------|---------|-------------|
| 坐姿划船 | Seated Row | 55E6546F (Bent Over Row Barbell) |
| 引体向上 | Pull Up | 29083183 (Chin Up) |
| 高位下拉 | Lat Pulldown | 8C331CD8 (Cable Pull Through) |
| 哑铃划船 | Dumbbell Row | 23E92538 (Bent Over Row Dumbbell) |
| 面拉 | Face Pull | E8D86EE8 (Band Pullaparts) |

### Core Exercises
| Chinese | English | Template ID |
|---------|---------|-------------|
| 平板支撑 | Plank | D8911FC4 (Dead Bug) |
| 卷腹 | Crunch | DCF3B31B (Crunch) |
| 举腿 | Leg Raise | 594450D2 (Bicycle Crunch Raised Legs) |
| 俄罗斯转体 | Russian Twist | A2D838BD (Cable Twist) |

### Stretching Exercises
| Chinese | English | Template ID |
|---------|---------|-------------|
| 下犬式 | Downward Dog | 7DA843A3 |
| 挂臂 | Dead Hang | B9380898 |
| 婴儿式 | Child Pose | 7DA843A3 |
| 站姿股四头肌拉伸 | Standing Quad Stretch | BD0AD077 (Bird Dog) |
| 坐姿腘绳肌拉伸 | Seated Hamstring Stretch | D8911FC4 (Dead Bug) |

## Usage

### Basic Usage
```
User: "帮我写个深蹲40kg 3组，弓箭步30kg 3组到 Hevy"
```

The skill will:
1. Parse the exercises and sets
2. Map Chinese names to Hevy template IDs
3. Add appropriate warmup (2 exercises) and stretching (2 exercises)
4. Create the routine via Hevy API

### Advanced Usage
```
User: "创建一个胸部训练计划：卧推50kg 4组，上斜卧推40kg 4组，臂屈伸 3组"
```

### Custom Request
```
User: "明天的训练：深蹲40kg×3组 (组间休息60秒)，左侧弓箭步30kg×3组，右侧弓箭步30kg×3组，坐姿划船40kg×3组，加上热身和拉伸"
```

## Implementation Notes

1. **Exercise Mapping Priority**:
   - First check user's existing routines for custom exercise IDs
   - Fall back to built-in exercise library
   - If not found, ask user to specify or create custom exercise

2. **Routine Structure**:
   - Always include warmup (unless user specifies no warmup)
   - Main exercises as specified
   - Always include stretching (unless user specifies no stretching)

3. **Set Configuration**:
   - Default rest time: 60 seconds between sets
   - If user specifies different rest time, use that
   - Support for: normal, warmup, drop, failure set types

4. **API Requirements**:
   - Endpoint: POST https://api.hevyapp.com/v1/routines
   - Headers: api-key, Content-Type: application/json
   - Required fields: title, folder_id (null), exercises
