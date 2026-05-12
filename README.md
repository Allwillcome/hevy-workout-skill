# Hevy Workout Skill

AI 驱动的智能训练计划生成器，支持自然语言输入并同步到 Hevy App。

## 功能特点

- 🇨🇳 **中文动作名称支持** - 输入"深蹲40kg×3组"，自动映射到 Hevy 动作
- 📝 **自然语言解析** - 灵活的训练计划描述格式
- 🏋️ **完整动作库** - 涵盖热身、力量、核心、拉伸等各类动作
- 🔄 **自动添加热身拉伸** - 默认包含热身和拉伸动作
- 🔒 **安全私密** - API Keys 本地存储，不上传服务器

## 安装

```bash
git clone https://github.com/Allwillcome/hevy-workout-skill.git
cd hevy-workout-skill
pip install requests  # 依赖项
```

## 使用方法

### 命令行

```bash
# 设置 API Key
export HEVY_API_KEY="your-api-key"

# 创建训练计划
python3 hevy_skill.py --title "明天训练" \
  --description "深蹲40kg×3组，弓箭步30kg×3组，坐姿划船40kg×3组"

# 不包含热身
python3 hevy_skill.py --title "力量训练" \
  --description "卧推50kg×4组" --no-warmup

# 验证 routine
python3 hevy_skill.py --verify <routine-id>
```

### Python API

```python
from hevy_skill import HevyWorkoutSkill

skill = HevyWorkoutSkill(api_key="your-api-key")

# 从自然语言创建
result = skill.create_from_description(
    title="胸部训练",
    description="卧推50kg×4组，上斜卧推40kg×4组，臂屈伸 3组"
)

# 验证
skill.verify_routine(result["routine"][0]["id"])
```

## 支持的动作

| 分类 | 动作 |
|------|------|
| 热身 | Jumping Jacks, High Knees, Burpees |
| 下肢 | Squat, Lunge, Deadlift, Glute Bridge |
| 上肢推 | Bench Press, Shoulder Press, Push-up |
| 上肢拉 | Seated Row, Pull Up, Dumbbell Row |
| 核心 | Plank, Crunch, Leg Raise |
| 拉伸 | Downward Dog, Dead Hang |

完整映射见 `hevy_skill.py` 中的 `EXERCISE_LIBRARY`。

## 动作库

`action_library.json` 包含从 wger 获取的英文动作库：

- Chest: 94 个动作
- Back: 158 个动作
- Shoulders: 108 个动作
- Legs: 209 个动作
- Arms: 139 个动作
- Core: 106 个动作
- Cardio: 35 个动作

更新动作库：
```bash
python3 fetch_wger_exercises.py
```

## Claude Code Skill

本仓库包含 Claude Code Skill 定义，可以在 Claude Code 中直接使用：

```
/hevy-workout 创建训练计划 "深蹲40kg×3组，卧推50kg×4组"
```

## 依赖

- Python 3.8+
- requests

## 获取 Hevy API Key

1. 打开 Hevy App
2. 进入 Settings → Integrations
3. 复制 API Key

## License

MIT
