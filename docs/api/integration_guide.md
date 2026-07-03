# 《慧点》智慧课堂 - Supabase 集成指南

> 🎯 面向前端(成员A)、后端/算法(成员B)、测试(成员D)的统一集成规范

---

## 1. 客户端初始化规范

### 1.1 标准初始化代码

**文件**: `lib/supabase.ts`

```typescript
import { createBrowserClient } from '@supabase/ssr';
import type { Database } from '@/types/supabase';

export const createSupabaseClient = () => {
  return createBrowserClient<Database>(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
  );
};

export const supabase = createSupabaseClient();
```

**服务端组件初始化**（`lib/supabase-server.ts`）:

```typescript
import { createServerClient } from '@supabase/ssr';
import { cookies } from 'next/headers';
import type { Database } from '@/types/supabase';

export const createServerSupabaseClient = () => {
  const cookieStore = cookies();

  return createServerClient<Database>(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
    {
      cookies: {
        get(name: string) {
          return cookieStore.get(name)?.value;
        },
        set(name: string, value: string, options: {}) {
          cookieStore.set({ name, value, ...options });
        },
        remove(name: string, options: {}) {
          cookieStore.delete({ name, ...options });
        },
      },
    }
  );
};
```

### 1.2 环境变量配置

**仅使用 Anon Key**，在 `.env.local` 中配置：

```env
NEXT_PUBLIC_SUPABASE_URL=https://your-project-id.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-public-key
```

### 1.3 🔒 绝对禁止操作清单

| 禁止操作 | 原因 |
|---------|------|
| 前端代码中使用 Service Role Key | 泄露后可绕过所有 RLS 策略 |
| 通过 `supabase.rpc()` 调用未授权函数 | 可能暴露敏感业务逻辑 |
| 在前端直接 `select *` 查询 | 可能返回敏感字段 |
| 绕过 Auth Session 进行查询 | 违反 RLS 设计，导致数据越权 |
| 在日志中打印完整的用户对象 | 可能包含敏感个人信息 |

---

## 2. 核心业务接口示例 (TypeScript)

### 2.1 获取班级学生列表

**要求**: 显式声明字段、必须携带 `class_id` 过滤、按 `current_weight DESC` 排序

```typescript
interface StudentRecord {
  id: string;
  student_no: string;
  name: string;
  current_weight: number;
  oj_score: number;
  github_contrib: number;
}

export async function getClassStudents(classId: string): Promise<StudentRecord[]> {
  const supabase = createSupabaseClient();
  
  const { data, error } = await supabase
    .from('students')
    .select('id, student_no, name, current_weight, oj_score, github_contrib')
    .eq('class_id', classId)
    .order('current_weight', { ascending: false });

  if (error) {
    console.error('获取学生列表失败:', error.message);
    throw error;
  }

  return data;
}
```

### 2.2 创建互动记录

**注意**: `type` 字段为枚举类型，`quality_rating` 有 CHECK 约束（1-5）

```typescript
type InteractionType = 'question' | 'code' | 'discuss';

interface CreateInteractionParams {
  classId: string;
  studentId: string;
  type: InteractionType;
  qualityRating: 1 | 2 | 3 | 4 | 5;
  note?: string;
}

export async function createInteraction(params: CreateInteractionParams) {
  const supabase = createSupabaseClient();
  
  const { data, error } = await supabase
    .from('interactions')
    .insert({
      class_id: params.classId,
      student_id: params.studentId,
      type: params.type,
      quality_rating: params.qualityRating,
      note: params.note?.slice(0, 500),
    })
    .select()
    .single();

  if (error) {
    console.error('创建互动记录失败:', error.message);
    throw error;
  }

  return data;
}
```

### 2.3 更新权重配置

**注意**: `config_json` 为 JSONB 类型，使用 upsert 操作

```typescript
interface WeightConfig {
  oj_weight: number;
  participation_weight: number;
  github_weight: number;
  base_weight: number;
}

export async function upsertWeightConfig(
  classId: string,
  config: WeightConfig
) {
  const supabase = createSupabaseClient();
  
  const { data, error } = await supabase
    .from('weight_configs')
    .upsert(
      {
        class_id: classId,
        config_json: config as unknown as object,
      },
      {
        onConflict: 'class_id',
      }
    )
    .select()
    .single();

  if (error) {
    console.error('更新权重配置失败:', error.message);
    throw error;
  }

  return data;
}

export async function getWeightConfig(classId: string): Promise<WeightConfig> {
  const supabase = createSupabaseClient();
  
  const { data, error } = await supabase
    .from('weight_configs')
    .select('config_json')
    .eq('class_id', classId)
    .single();

  if (error) {
    return {
      oj_weight: 0.3,
      participation_weight: 0.5,
      github_weight: 0.2,
      base_weight: 1.0,
    };
  }

  return data.config_json as WeightConfig;
}
```

---

## 3. RLS 策略速查矩阵

| 表名 | 教师权限 | 学生权限 | 管理员权限 | 常见报错/异常 |
|------|---------|---------|-----------|--------------|
| **profiles** | 查看/更新自己 | 查看/更新自己 | 查看所有 | `42501` - 无权限查看他人资料 |
| **classes** | 查看/创建/更新/删除自己的班级 | 无权限 | 查看所有 | `42501` - 非本人班级 |
| **students** | 管理本班学生（CRUD） | ⚠️ 查看所有学生（非仅自己） | 查看所有 | 返回空数组（跨班查询时） |
| **weight_configs** | 管理本班配置（CRUD） | 完全不可见 | 查看所有 | 返回空数组（学生查询时） |
| **interactions** | 管理本班记录（CRUD） | 仅查看自己的记录 | 查看所有 | 返回空数组（跨班查询时） |

### 💡 关键说明

- **classes/students/interactions**：查询时必须携带 `class_id` 过滤条件，RLS 策略依赖此字段验证教师权限
- **学生跨班查询**：不会报错，而是返回空数组，前端需做好空数据处理
- **weight_configs**：学生角色完全不可见，即使携带正确 `class_id` 也返回空数组
- **profiles**：管理员角色目前无专属 RLS 策略，需要后续扩展

### 🔒 安全警告

**students 表存在安全隐患**：当前 RLS 策略允许任意学生查看所有学生记录，而非仅自己的记录。策略条件 `EXISTS (SELECT 1 FROM public.profiles p WHERE p.id = auth.uid() AND p.role = 'student')` 仅验证用户是学生角色，未验证记录归属。建议后续优化为：

```sql
CREATE POLICY "Students can view own record" ON public.students
    FOR SELECT USING (
        EXISTS (SELECT 1 FROM public.profiles p 
            WHERE p.id = auth.uid() AND p.role = 'student'
            AND p.id = (SELECT s.id FROM public.students s WHERE s.id = auth.uid())
        )
    );
```

> ⚠️ 此优化需要调整数据库设计，使 `students.id` 与 `profiles.id` 建立关联。当前设计下，学生记录与用户身份无直接关联。

---

## 4. 性能优化与最佳实践

### 4.1 索引利用

**interactions 表查询必须命中联合索引** `idx_interactions_class_ts`：

```typescript
// ✅ 推荐：命中 class_id + timestamp 联合索引
const { data } = await supabase
  .from('interactions')
  .select('id, type, quality_rating, timestamp')
  .eq('class_id', classId)
  .gte('timestamp', startDate)
  .lte('timestamp', endDate)
  .order('timestamp', { ascending: false });

// ❌ 不推荐：仅使用 timestamp 过滤，无法命中联合索引
const { data } = await supabase
  .from('interactions')
  .select('id, type, quality_rating')
  .gte('timestamp', startDate);
```

### 4.2 批量操作建议

**Excel 导入学生时**，建议每批插入 50-100 条记录：

```typescript
async function batchInsertStudents(students: StudentRecord[], classId: string) {
  const BATCH_SIZE = 50;
  const supabase = createSupabaseClient();
  
  for (let i = 0; i < students.length; i += BATCH_SIZE) {
    const batch = students.slice(i, i + BATCH_SIZE).map(s => ({
      class_id: classId,
      student_no: s.student_no,
      name: s.name,
      current_weight: s.current_weight,
      oj_score: s.oj_score,
      github_contrib: s.github_contrib,
    }));

    const { error } = await supabase.from('students').insert(batch);
    if (error) {
      console.error(`批量插入失败 (批次 ${i/BATCH_SIZE + 1}):`, error.message);
      throw error;
    }
  }
}
```

### 4.3 🔒 敏感字段保护

| 表名 | 敏感字段 | 保护措施 |
|------|---------|---------|
| **profiles** | `id` (UUID) | 不在前端日志中打印完整 UUID |
| **students** | `student_no`, `oj_score` | 仅教师角色可查看 |
| **interactions** | `quality_rating`, `note` | 学生仅可查看自己的记录 |
| **weight_configs** | `config_json` | 学生完全不可见 |

---

## 5. Edge Functions 预留接口说明

以下逻辑**必须**在 Edge Functions 中实现，严禁在前端执行：

| 函数名 | 功能说明 | 为何不能在前端实现 |
|--------|---------|-------------------|
| **weighted-draw** | 基于权重算法的随机点名 | 防止学生篡改权重数据，确保算法不可预测 |
| **recalculate-weights** | 根据互动记录重新计算学生权重 | 涉及复杂业务逻辑，需保持算法一致性 |
| **parse-student-excel** | 解析 Excel 文件并批量导入学生 | 涉及文件处理，前端无文件系统权限 |

### Edge Functions 调用示例

```typescript
export async function weightedDraw(classId: string): Promise<string> {
  const supabase = createSupabaseClient();
  
  const { data, error } = await supabase.functions.invoke('weighted-draw', {
    body: { class_id: classId },
  });

  if (error) {
    console.error('加权抽取失败:', error.message);
    throw error;
  }

  return data.student_id;
}
```

---

## 6. 常见问题排查清单

### RLS 拦截 / 空数据排查流程

```
□ 检查用户是否已登录（supabase.auth.getUser() 返回有效用户）
□ 检查用户角色是否正确（profiles.role 应为 'teacher' 或 'student'）
□ 检查查询是否携带必要的过滤条件（class_id 必须传递）
□ 检查 Service Role Key 是否意外暴露（前端应仅使用 Anon Key）
□ 检查 Supabase Dashboard 中 RLS 策略是否已启用
□ 检查外键关联是否完整（teacher_id/class_id 引用的记录是否存在）
□ 检查网络请求是否返回 42501 错误（权限不足）
□ 检查浏览器控制台是否有 Auth Session 过期警告
□ 检查数据库表中是否存在测试数据
□ 检查 Edge Functions 是否部署成功并启用
```

### 快速验证技巧

```typescript
// 调试时临时检查权限状态
async function debugAuthStatus() {
  const supabase = createSupabaseClient();
  const { data: { user } } = await supabase.auth.getUser();
  
  if (!user) {
    console.log('❌ 用户未登录');
    return;
  }
  
  const { data: profile } = await supabase
    .from('profiles')
    .select('role, username')
    .eq('id', user.id)
    .single();
  
  console.log('✅ 用户已登录:', {
    userId: user.id,
    role: profile?.role,
    username: profile?.username,
  });
}
```

---

## 附录：TypeScript 类型定义参考

```typescript
export type UserRole = 'teacher' | 'student' | 'admin';
export type InteractionType = 'question' | 'code' | 'discuss';

export interface Profile {
  id: string;
  username: string;
  role: UserRole;
  created_at: string;
}

export interface Class {
  id: string;
  teacher_id: string;
  class_name: string;
  course_name: string;
  created_at: string;
}

export interface Student {
  id: string;
  class_id: string;
  student_no: string;
  name: string;
  current_weight: number;
  oj_score: number;
  github_contrib: number;
}

export interface Interaction {
  id: string;
  class_id: string;
  student_id: string;
  type: InteractionType;
  quality_rating: 1 | 2 | 3 | 4 | 5;
  timestamp: string;
  note?: string;
}

export interface WeightConfig {
  oj_weight: number;
  participation_weight: number;
  github_weight: number;
  base_weight: number;
}
```