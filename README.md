# 慧点 - 智慧课堂互动管理系统

基于 Supabase + Next.js 的智慧课堂互动系统，核心功能是基于权重算法的随机点名，旨在提升课堂互动效率和学生参与度。

## ✨ 核心功能

- **智能随机点名**：基于学生 OJ 积分、课堂表现等多维度权重算法的公平随机点名
- **班级管理**：创建和管理多个班级，支持教师专属授课空间
- **学生档案**：记录学生基本信息、OJ 积分、GitHub 贡献等数据
- **互动记录**：追踪课堂提问、代码展示、讨论等互动行为，量化学习参与度
- **权重配置**：灵活配置各维度权重参数，支持个性化教学策略
- **实时反馈**：课堂互动数据实时统计与可视化展示

## 🛠️ 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| 前端 | Next.js 14+ | React 全栈框架，支持 SSR/SSG |
| 后端 | Supabase | PostgreSQL 数据库 + Edge Functions |
| 认证 | Supabase Auth | 完整的用户认证与权限管理 |
| 数据初始化 | Python | 测试数据生成与数据库初始化脚本 |

## 🚀 快速开始

### 环境要求

- Node.js >= 18
- Python >= 3.8
- Supabase 账号

### 安装依赖

```bash
# 前端依赖
npm install

# Python 依赖（用于数据初始化）
pip install python-dotenv faker supabase
```

### 配置环境变量

项目需要两个独立的环境变量文件：

**1. 根目录 `.env`（用于 Python 脚本）**

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入 Supabase 服务密钥：

```env
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_SERVICE_KEY=your-service-role-key
```

> **注意**：此处必须使用 **service_role key**（而非 anon key），用于绕过 RLS 行级安全策略进行数据写入。

**2. Next.js `.env.local`（用于前端）**

```bash
cp .env.local.example .env.local
```

编辑 `.env.local` 文件，填入 Supabase 公开密钥：

```env
NEXT_PUBLIC_SUPABASE_URL=https://your-project-id.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-public-key
```

> **注意**：前端使用 **anon key**，通过 RLS 策略控制数据访问权限。

### 运行开发服务器

```bash
npm run dev
```

访问 http://localhost:3000 查看应用。

## 📊 数据库初始化

首次部署时，需要执行 SQL 建表脚本并插入测试数据。

### 步骤 1：执行建表脚本

在 Supabase Dashboard 的 SQL Editor 中执行 [smart_classroom_supabase.sql](database/smart_classroom_supabase.sql) 文件，创建所有表和 RLS 策略。

### 步骤 2：插入测试数据

运行 Python 脚本生成测试数据：

```bash
python scripts/seed_data.py
```

脚本将自动创建：
- 1 个教师账户
- 1 个班级（2024级计算机科学与技术1班）
- 20 名学生（随机中文姓名、OJ积分 100-2000、权重 0.8-1.5）
- 5 条互动记录

> **重要**：执行此脚本必须使用 `SUPABASE_SERVICE_KEY`，否则 RLS 策略会阻止数据写入。

## 📁 项目目录结构

```
smart-classroom/
├── app/                      # Next.js 应用路由
│   ├── (auth)/               # 认证相关页面
│   ├── admin/                # 教师管理后台
│   ├── classroom/            # 课堂互动页面
│   ├── layout.tsx            # 全局布局
│   └── page.tsx              # 首页
├── components/               # 可复用组件
│   ├── Dashboard/            # 仪表盘组件
│   ├── RandomPicker/         # 随机点名组件
│   ├── StudentList/          # 学生列表组件
│   └── InteractionRecord/    # 互动记录组件
├── database/                 # 数据库相关
│   └── smart_classroom_supabase.sql  # 建表脚本
├── scripts/                  # Python 脚本
│   └── seed_data.py          # 测试数据初始化脚本
├── supabase/                 # Supabase 配置（CLI）
│   └── functions/            # Edge Functions
├── lib/                      # 工具函数
│   └── supabase.ts           # Supabase 客户端配置
├── .env.example              # Python 环境变量模板
├── .env.local.example        # Next.js 环境变量模板
├── .gitignore                # Git 忽略配置
├── package.json              # 前端依赖配置
└── README.md                 # 项目说明文档
```

## 👥 团队成员分工

| 成员 | 角色 | 职责 |
|------|------|------|
| 成员A | 前端开发 | Next.js 页面开发、组件设计、交互优化 |
| 成员B | 后端算法 | 权重算法设计、Edge Functions 实现、业务逻辑开发 |
| 成员C | 数据库架构 | PostgreSQL 表结构设计、RLS 策略配置、索引优化 |
| 成员D | 测试统筹 | 测试用例编写、功能测试、性能测试、Bug 管理 |

## 📄 许可证

MIT License