-- ============================================================
-- 1. 创建枚举类型 (PostgreSQL 方式)
-- ============================================================
DO $$ BEGIN
    CREATE TYPE user_role AS ENUM ('teacher', 'student', 'admin');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE interaction_type AS ENUM ('question', 'code', 'discuss');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- ============================================================
-- 2. 用户资料表 (Profiles)
-- 注意: 密码由 Supabase Auth 管理, 此表仅存储业务角色信息
-- ============================================================
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID REFERENCES auth.users(id) ON DELETE CASCADE PRIMARY KEY,
    username VARCHAR(64) UNIQUE NOT NULL,
    role user_role NOT NULL DEFAULT 'student',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE public.profiles IS '用户资料表 - 关联 Supabase Auth';

-- RLS: 用户可以查看自己的资料
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Users can view own profile" ON public.profiles
    FOR SELECT USING (auth.uid() = id);
CREATE POLICY "Users can update own profile" ON public.profiles
    FOR UPDATE USING (auth.uid() = id);

-- ============================================================
-- 3. 班级表 (Classes)
-- ============================================================
CREATE TABLE IF NOT EXISTS public.classes (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    teacher_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE RESTRICT,
    class_name VARCHAR(128) NOT NULL,
    course_name VARCHAR(128) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE public.classes IS '班级表';
CREATE INDEX idx_classes_teacher_id ON public.classes(teacher_id);

-- RLS: 教师只能看到自己创建的班级
ALTER TABLE public.classes ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Teachers can view own classes" ON public.classes
    FOR SELECT USING (auth.uid() = teacher_id);
CREATE POLICY "Teachers can insert own classes" ON public.classes
    FOR INSERT WITH CHECK (auth.uid() = teacher_id);
CREATE POLICY "Teachers can update own classes" ON public.classes
    FOR UPDATE USING (auth.uid() = teacher_id);
CREATE POLICY "Teachers can delete own classes" ON public.classes
    FOR DELETE USING (auth.uid() = teacher_id);

-- ============================================================
-- 4. 学生名单表 (Students)
-- ============================================================
CREATE TABLE IF NOT EXISTS public.students (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    class_id UUID NOT NULL REFERENCES public.classes(id) ON DELETE CASCADE,
    student_no VARCHAR(32) NOT NULL,
    name VARCHAR(64) NOT NULL,
    current_weight DECIMAL(5,2) NOT NULL DEFAULT 1.00,
    oj_score INTEGER NOT NULL DEFAULT 0,
    github_contrib INTEGER NOT NULL DEFAULT 0,
    CONSTRAINT uk_class_student_no UNIQUE(class_id, student_no)
);

COMMENT ON TABLE public.students IS '学生名单表';
CREATE INDEX idx_students_class_id ON public.students(class_id);

-- RLS: 教师可管理本班学生, 学生可查看自己
ALTER TABLE public.students ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Teachers manage students in their classes" ON public.students
    FOR ALL USING (
        EXISTS (SELECT 1 FROM public.classes c WHERE c.id = class_id AND c.teacher_id = auth.uid())
    );
CREATE POLICY "Students can view own record" ON public.students
    FOR SELECT USING (
        EXISTS (SELECT 1 FROM public.profiles p WHERE p.id = auth.uid() AND p.role = 'student')
    );

-- ============================================================
-- 5. 权重配置表 (Weight Configs)
-- ============================================================
CREATE TABLE IF NOT EXISTS public.weight_configs (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    class_id UUID NOT NULL REFERENCES public.classes(id) ON DELETE CASCADE,
    config_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    CONSTRAINT uk_weight_configs_class_id UNIQUE(class_id)
);

COMMENT ON TABLE public.weight_configs IS '权重配置表 - JSONB存储灵活指标';
CREATE INDEX idx_weight_configs_class_id ON public.weight_configs(class_id);

-- RLS: 仅班级教师可操作
ALTER TABLE public.weight_configs ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Teachers manage weight configs" ON public.weight_configs
    FOR ALL USING (
        EXISTS (SELECT 1 FROM public.classes c WHERE c.id = class_id AND c.teacher_id = auth.uid())
    );

-- ============================================================
-- 6. 互动记录表 (Interactions)
-- ============================================================
CREATE TABLE IF NOT EXISTS public.interactions (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    class_id UUID NOT NULL REFERENCES public.classes(id) ON DELETE CASCADE,
    student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
    type interaction_type NOT NULL,
    quality_rating SMALLINT NOT NULL DEFAULT 3 CHECK (quality_rating >= 1 AND quality_rating <= 5),
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    note TEXT
);

COMMENT ON TABLE public.interactions IS '课堂互动记录表';
CREATE INDEX idx_interactions_class_id ON public.interactions(class_id);
CREATE INDEX idx_interactions_student_id ON public.interactions(student_id);
CREATE INDEX idx_interactions_timestamp ON public.interactions(timestamp);
CREATE INDEX idx_interactions_class_ts ON public.interactions(class_id, timestamp);

-- RLS: 教师可读写本班记录, 学生只读自己
ALTER TABLE public.interactions ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Teachers manage interactions" ON public.interactions
    FOR ALL USING (
        EXISTS (SELECT 1 FROM public.classes c WHERE c.id = class_id AND c.teacher_id = auth.uid())
    );
CREATE POLICY "Students can view own interactions" ON public.interactions
    FOR SELECT USING (
        EXISTS (SELECT 1 FROM public.students s WHERE s.id = student_id 
            AND EXISTS (SELECT 1 FROM public.profiles p WHERE p.id = auth.uid() AND p.role = 'student'))
    );