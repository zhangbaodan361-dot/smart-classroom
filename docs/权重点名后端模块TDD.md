权重点名后端模块 TDD 技术设计文档

文件路径：`docs/权重点名后端模块TDD.md`

&#x20;一、文档基础信息

1\. 模块名称：权重点名、权重计算、均衡分组后端服务

2\. 当前版本：MVP简化版（仅OJ+GitHub双维度加权）

3\. 迭代说明：完整多维度加权、人工调权重、出勤/课堂表现分值功能二期迭代实现

4\. 开发人员：后端开发

5\. 依赖数据库：Supabase

6\. 开发密钥规范：service\_role管理员密钥用于批量数据库读写，anon密钥仅前端页面使用



&#x20;二、环境与数据库规范

2.1 本地环境配置规范

项目根目录新建`.env`文件存储数据库密钥，`.gitignore`屏蔽该文件，禁止上传密钥至代码仓库。

.env配置内容模板：

```env

SUPABASE\_URL=https://xxx.supabase.co

SUPABASE\_SERVICE\_KEY=管理员service\_role密钥

```

&#x20;2.2 两种密钥权限区分

| 密钥类型 | 使用场景 | 权限限制 |

|--------|--------|---------|

| anon匿名密钥 | 前端页面 | 受RLS行级安全限制，仅可查询自身、本班数据，无法批量修改学生权重 |

| service\_role管理员密钥 | 后端Python原型、Supabase Edge Function | 绕过RLS权限限制，支持批量计算、批量更新学生权重、批量写入点名记录 |



&#x20;2.3 数据库现状梳理

&#x20;2.3.1 现有数据表（全部已创建完成）

1\. `classes`：班级信息表

2\. `students`：学生基础信息表

3\. `interactions`：课堂点名、互动记录表

4\. `profiles`：师生用户账号表

5\. `weight\_configs`：班级独立权重配置表



&#x20;2.3.2 当前已补齐强制必备字段（不可延后）

`interactions` 表新增字段：`cool\_until timestamptz`

作用：存储学生点名冷却截止时间，实现「短期防重复点名」核心冷却机制。



&#x20;2.3.3 二期迭代补充字段（当前简化开发，后续统一改造）

`students` 表新增3个权重维度字段：

1\. `base\_weight numeric`：教师手动调整学生基准权重

2\. `attend\_score int4`：学生出勤统计分值

3\. `class\_performance\_score numeric`：累计课堂答题表现分



&#x20;2.3.4 MVP简化版权重计算公式（当前开发使用）

仅使用现有`oj\_score`、`github\_contrib`两个字段计算综合权重

```

current\_weight = oj\_score \* oj\_rate + github\_contrib \* github\_rate

```

系数来源：`weight\_configs.config\_json`，每个班级独立配置OJ、GitHub换算比例。



&#x20;2.3.5 二期完整版权重公式（后续扩展）

```

current\_weight = base\_weight

\+ oj\_score \* oj\_rate

\+ github\_contrib \* github\_rate

\+ attend\_score \* attend\_rate

\+ class\_performance\_score \* performance\_rate

```



&#x20;三、统一接口规范

&#x20;3.1 全局统一返回格式

```json

{

&#x20; "code": 0,

&#x20; "msg": "操作提示文本",

&#x20; "data": {}

}

```

\- code=0：请求成功

\- code≠0：业务异常，对应错误提示msg



3.2 全局错误码定义

| 错误码 | 说明 |

|-------|------|

| 1001 | class\_id不存在，班级未找到 |

| 1002 | 目标班级无学生数据 |

| 1003 | 班级全部学生处于冷却周期，无法点名 |

| 5001 | 数据库读写操作异常 |

| 5002 | 班级权重配置缺失 |



&#x20;四、后端接口详细设计

&#x20;接口1：POST /draw 加权随机点名接口

&#x20;请求入参

```json

{

&#x20; "class\_id": "uuid字符串，目标班级ID",

&#x20; "current\_time": "timestamptz格式当前时间"

}

```

&#x20;业务执行逻辑

1\. 根据`class\_id`查询该班级全部学生；

2\. 遍历每个学生，查询其最新一条互动记录的`cool\_until`；

3\. 冷却判断：若`current\_time < cool\_until`，该学生临时权重衰减为原权重的0.3；

4\. 读取本班权重配置，按简化公式计算所有学生实时权重；

5\. 根据权重概率随机抽取1名学生；

6\. 读取配置内冷却时长，计算冷却截止时间；

7\. 向`interactions`插入一条提问记录，写入学生ID、班级ID、`cool\_until`、互动类型。

返回data示例

```json

{

&#x20; "student\_id": "xxx",

&#x20; "student\_name": "张三",

&#x20; "calc\_weight": 1.45

}

```



接口2：GET /weight-calc 班级批量权重计算接口

请求入参

路径参数：`class\_id`

业务执行逻辑

1\. 根据`class\_id`查询`weight\_configs`获取OJ、GitHub换算系数；

2\. 查询班级下全部学生数据；

3\. 循环使用简化公式计算每个学生`current\_weight`；

4\. 批量更新students表权重字段。

返回data示例

```json

{

&#x20; "class\_id": "xxx",

&#x20; "update\_student\_count": 20

}

```



接口3：POST /group-create 学生均衡分组接口

&#x20;请求入参

```json

{

&#x20; "class\_id": "班级uuid",

&#x20; "group\_num": 4

}

```

&#x20;业务执行逻辑

1\. 查询班级全部学生及各自`current\_weight`；

2\. 学生按权重从高到低排序；

3\. 蛇形分配规则：第一轮正向1、2、3、4，第二轮反向4、3、2、1循环填充；

4\. 输出分组结果，保证各组平均权重差值最小。

返回data示例

```json

{

&#x20; "groups": \[

&#x20;   \[{"student\_id":"xxx","student\_name":"张三","weight":1.3}],

&#x20;   \[{"student\_id":"xxx","student\_name":"李四","weight":1.1}]

&#x20; ]

}

```



接口4：PUT /weight-adjust 学生手动权重调整（预留空接口，二期迭代实现）

当前仅保留接口定义，无实际业务逻辑；待二期新增`base\_weight`字段后，实现单学生基准权重修改，并自动刷新`current\_weight`。



接口5：POST /feedback-save 课堂反馈提交（延后迭代）

用于存储学生课堂听懂/未听懂反馈，当前版本暂不开发，二期补充数据表与逻辑。



&#x20;五、三大核心算法设计

&#x20;5.1 冷却过滤加权抽取算法

输入：班级学生列表、当前时间、班级权重配置

输出：抽中单个学生

流程：

1\. 读取学生基础权重；

2\. 判断冷却时间，冷却学生权重衰减；

3\. 生成权重概率池；

4\. 基于加权随机算法抽取学生；

5\. 生成新冷却时间写入互动记录表。



5.2 简化版双维度权重计算算法

输入：单学生oj\_score、github\_contrib，班级配置oj\_rate、github\_rate

输出：current\_weight综合权重

计算公式：

`current\_weight = oj\_score \* oj\_rate + github\_contrib \* github\_rate`



5.3 蛇形均衡分组算法

输入：带权重学生列表、分组数量

输出：均分小组列表

流程：

1\. 学生权重降序排序；

2\. 正向、反向交替填充分组；

3\. 平衡各组总权重，避免一组全是高分/低分学生。



六、开发步骤规划

1\. 本地环境校验：完成.env配置、数据库连通脚本校验（已完成）；

2\. 本地Python开发算法原型，自测权重计算、点名冷却、分组逻辑；

3\. 将Python业务逻辑迁移至Supabase Edge Function，实现线上接口；

4\. 配合前端完成接口联调，基础点名、权重、分组功能交付；

5\. 二期迭代：新增students三张权重字段，升级完整五维权重公式，完善人工调权重、课堂表现自适应逻辑。



七、二期迭代改造清单

1\. 数据库新增`base\_weight`、`attend\_score`、`class\_performance\_score`字段；

2\. 升级权重计算公式，纳入出勤、课堂表现、人工基准权重；

3\. 完善`/weight-adjust`接口，支持教师手动修改学生基准权重；

4\. 新增自动更新课堂表现分逻辑：每次点名根据答题评分增减`class\_performance\_score`；

5\. 扩展`weight\_configs.config\_json`，增加出勤、课堂表现系数、冷却时长配置；

6\. 开发学生课堂反馈完整业务与数据表。

