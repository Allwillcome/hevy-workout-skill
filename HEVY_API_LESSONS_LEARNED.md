# Hevy API 集成踩坑记录

## 问题：训练数据写入后 App 看不到

### 核心坑点：Workout vs Routine

**错误做法**：
```python
# ❌ 直接创建 Workout（训练记录）
POST /v1/workouts
{
  "workout": {
    "title": "全身自重训练",
    "start_time": "2026-05-01T15:44:29+00:00",
    "exercises": [...]
  }
}
```

**正确做法**：
```python
# ✅ 创建 Routine（训练计划模板）
POST /v1/routines
{
  "routine": {
    "title": "全身自重训练",
    "folder_id": null,
    "notes": "描述",
    "exercises": [...]
  }
}
```

**原因**：
- Hevy 的设计流程是：**Routine → 用户选择开始 → 完成 → 生成 Workout**
- Workout 是已完成的历史记录
- Routine 是可重复使用的训练计划模板
- App 主界面显示的是从 Routine 完成的 Workout，不是 API 直接创建的

---

## API 字段错误

### 1. `rest_seconds` 位置错误

**错误**：
```python
{
  "exercises": [{
    "exercise_template_id": "xxx",
    "rest_seconds": 30,  # ❌ 不在 exercises 级别
    "sets": [...]
  }]
}
```

**正确**：
```python
{
  "exercises": [{
    "exercise_template_id": "xxx",
    # rest_seconds 移除或放在其他位置
    "sets": [...]
  }]
}
```

错误信息：`"workout.exercises[0].rest_seconds" is not allowed`

### 2. 缺少 `is_private` 字段

**错误**：
```python
{
  "workout": {
    "title": "...",
    "exercises": [...]
    # ❌ 缺少 is_private
  }
}
```

**正确**：
```python
{
  "workout": {
    "title": "...",
    "exercises": [...],
    "is_private": False  # ✅ 必需字段
  }
}
```

错误信息：`"workout.is_private" is required`

---

## 时间设置问题

**错误**：开始和结束时间相同
```python
start_time = datetime.now()
end_time = datetime.now()  # ❌ 相同时间
```

**正确**：设置合理的持续时间
```python
start_time = datetime.now()
end_time = start_time + timedelta(minutes=20)  # ✅ 20分钟训练
```

---

## 动作匹配问题

### 字段名错误

Hevy API 使用 `title` 不是 `name`：
```python
# ❌ 错误
for t in templates["exercise_templates"]:
    if t.get("name", "").lower() == exercise_name.lower():
        return t.get("id")

# ✅ 正确
for t in templates["exercise_templates"]:
    if t.get("title", "").lower() == exercise_name.lower():
        return t.get("id")
```

### 模糊匹配

中文动作名需要映射到英文名：
```python
cn_to_en = {
    "开合跳": "jumping jacks",
    "深蹲": "squat",
    "俯卧撑": "push-up",
    # ...
}
```

---

## App 刷新延迟

API 创建后 App 不会立即显示，需要：
1. 下拉刷新
2. 或者重启 App

---

## Hevy 动作库限制

Hevy 标准动作库缺少基础动作：
- 没有 Jumping Jacks（开合跳）
- 没有 High Knees（高抬腿）
- 没有 基础 Squat/Push-up（只有变式）

**解决方案**：
1. 在 App 中手动创建自定义动作
2. 或使用现有接近动作替代

---

## 最终可用代码

```python
from hevy_client import HevyClient
from datetime import timedelta

client = HevyClient(api_key="your_api_key")

# 创建 Routine（训练计划）
routine_data = {
    "routine": {
        "title": "训练名称",
        "folder_id": None,
        "notes": "训练描述",
        "exercises": [
            {
                "exercise_template_id": "模板ID",
                "sets": [
                    {
                        "type": "normal",  # normal|warmup|dropset
                        "weight_kg": 0,
                        "reps": 12,
                        "duration_seconds": None,  # 拉伸时用这个
                    }
                ]
            }
        ]
    }
}

result = client.create_routine(routine_data)
print(f"Routine ID: {result['routine'][0]['id']}")
```

---

## API 端点总结

| 端点 | 用途 | 是否在 App 显示 |
|------|------|----------------|
| `POST /v1/workouts` | 创建训练记录 | ❌ 不显示（或不在预期位置） |
| `POST /v1/routines` | 创建训练计划 | ✅ 显示在 Routines 页面 |
| `GET /v1/exercise_templates` | 获取动作列表 | - |
| `GET /v1/routines` | 获取训练计划列表 | - |
| `GET /v1/workouts` | 获取训练记录列表 | - |

---

## 相关文件

- `hevy_client.py` - Hevy API 客户端
- `xunji_client.py` - 训记 API 客户端（参考对比）
- `TRAINING_DESIGN_SPEC.md` - 训练设计规范
