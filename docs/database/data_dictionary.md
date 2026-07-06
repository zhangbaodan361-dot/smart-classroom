# 数据字典

> 📌 本文档为《慧点》智慧课堂互动管理系统数据库字段权威说明，前端表单校验、后端算法输入、测试用例编写均以此为准。

## 1. profiles (用户资料表)
| 字段名 | 类型 | 必填 | 默认值 | 说明 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| id | UUID | ✅ | gen_random_uuid() | 用户唯一标识 | 关联 auth.users.id，禁止手动插入 |
| username | VARCHAR(64) | ✅ | - | 用户名/姓名 | 全局唯一约束，用于显示名称 |
| role | user_role | ✅ | 'student' | 角色枚举 | teacher / student / admin |
| created_at | TIMESTAMPTZ | ✅ | NOW() | 账号创建时间 | 自动填充，不可修改 |

## 2. classes (班级表)
| 字段名 | 类型 | 必填 | 默认值 | 说明 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| id | UUID | ✅ | gen_random_uuid() | 班级唯一标识 | 主键 |
| teacher_id | UUID | ✅ | - | 授课教师ID | FK → profiles.id，ON DELETE RESTRICT |
| class_name | VARCHAR(128) | ✅ | - | 班级名称 | 如"计科2301班" |
| course_name | VARCHAR(128) | ✅ | - | 课程名称 | 如"数据结构与算法" |
| created_at | TIMESTAMPTZ | ✅ | NOW() | 班级创建时间 | 自动填充 |

## 3. students (学生名单表)
| 字段名 | 类型 | 必填 | 默认值 | 说明 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| id | UUID | ✅ | gen_random_uuid() | 学生记录唯一标识 | 主键 |
| class_id | UUID | ✅ | - | 所属班级ID | FK → classes.id，ON DELETE CASCADE |
| student_no | VARCHAR(32) | ✅ | - | 学号 | 联合唯一(class_id, student_no)，导入时去重依据 |
| name | VARCHAR(64) | ✅ | - | 学生姓名 | 抽取动画展示字段 |
| current_weight | DECIMAL(5,2) | ✅ | 1.00 | 当前抽取权重 | 范围0.00-999.99，加权随机算法核心输入 |
| oj_score | INTEGER | ✅ | 0 | OJ平台积分 | 计算机专业特色权重指标 |
| github_contrib | INTEGER | ✅ | 0 | GitHub贡献数 | 计算机专业特色权重指标 |

## 4. weight_configs (权重配置表)
| 字段名 | 类型 | 必填 | 默认值 | 说明 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| id | UUID | ✅ | gen_random_uuid() | 配置记录唯一标识 | 主键 |
| class_id | UUID | ✅ | - | 所属班级ID | FK → classes.id，ON DELETE CASCADE |
| config_json | JSONB | ✅ | '{}'::jsonb | 权重指标比例配置 | 格式示例: {"attendance": 0.2, "homework": 0.3, "performance": 0.5} |

## 5. interactions (互动记录表)
| 字段名 | 类型 | 必填 | 默认值 | 说明 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| id | UUID | ✅ | gen_random_uuid() | 互动记录唯一标识 | 主键 |
| class_id | UUID | ✅ | - | 所属班级ID | FK → classes.id，ON DELETE CASCADE |
| student_id | UUID | ✅ | - | 被抽中学生ID | FK → students.id，ON DELETE CASCADE |
| type | interaction_type | ✅ | - | 互动类型枚举 | question(提问) / code(代码讲解) / discuss(讨论) |
| quality_rating | SMALLINT | ✅ | 3 | 回答质量评分 | 范围1-5，CHECK约束: >=1 AND <=5 |
| timestamp | TIMESTAMPTZ | ✅ | NOW() | 互动发生时间 | 自动填充，统计图表X轴依据 |
| note | TEXT | ❌ | NULL | 教师备注 | 记录回答要点、需改进问题等 |