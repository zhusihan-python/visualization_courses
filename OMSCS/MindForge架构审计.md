# MindForge 与 CS 6601 接入审计

2026-12-08 · 本地源码审计与隔离库回归。MindForge 基线为 `a34c5d9e`，工作区含未提交修改，包括诊断引擎。以下结论对应所读工作区。未连接生产库、执行发布或验证线上开关。P0 本地放行门禁已通过，可进入 P1。

**建议共用 Topic 结构和平台学习流程，保留课程专属交互与判分。** 首次试点在隔离环境用原生题验证推荐，再用 S7 验证多步作答。当前网页仍独立运行。

## 哪些模块可以复用

下表的复用仅指代码候选。DAG、诊断、置信度与 FIRe 的跨学科行为均需校准。文中路径指向工作区，固定版本差异见下节。

| 环节 | 代码证据与边界 | 接入决定 |
|---|---|---|
| 课程、知识点、先修 | [表结构](/Users/allen/Projects/mindforge/app/db/postgres_migrations.py#L236)支持主课程、层级、难度、内容与元数据。[先修边](/Users/allen/Projects/mindforge/app/db/postgres_migrations.py#L361)支持权重和关键性 | 复用。章节用父子层级，能力依赖用先修边。只把可独立评估的能力放进诊断范围 |
| 内容访问 | [权限服务](/Users/allen/Projects/mindforge/app/services/content_entitlement.py#L88)合并主课程与关联课程。[诊断候选](/Users/allen/Projects/mindforge/app/services/diagnostic_engine.py#L550)和[知识前沿](/Users/allen/Projects/mindforge/app/services/diagnostic_engine.py#L770)按主课程筛选，前沿要求 level ≥ 2 | 复用权限检查。首版给 CS 独立 ID 和全局唯一 slug。只加 course_topics 关联无法保证进入另一门课的诊断 |
| 诊断选题与证据 | [选题](/Users/allen/Projects/mindforge/app/services/diagnostic_engine.py#L507)考虑先修状态及候选回退，确认题仅见于工作区改动。[处理作答](/Users/allen/Projects/mindforge/app/services/diagnostic_engine.py#L855)更新主 Topic，传播正负证据并记录覆盖范围 | 复用引擎。区分直接作答与间接推断。关联覆盖不能表达同一题里几个字段各自的对错 |
| 推荐与任务 | [推荐规则](/Users/allen/Projects/mindforge/app/services/diagnostic_recommendations.py#L122)优先取知识前沿，前沿为空才取缺口，最多五项。[完成时冻结](/Users/allen/Projects/mindforge/app/api/v1/diagnostic.py#L1585)，[显式应用](/Users/allen/Projects/mindforge/app/api/v1/diagnostic.py#L1279)后检查资格、掌握情况和已有任务 | 复用快照和幂等建任务。题内即时追问由课程处理，不能假定每次答错都会立即创建补课任务 |
| 难度和复习 | [任务选题](/Users/allen/Projects/mindforge/app/services/task_service.py#L583)有 FIRe 时按掌握度匹配选择题，缺数据或题量不足可随机回退。[普通任务结算](/Users/allen/Projects/mindforge/app/api/v1/tasks.py#L879)另有掌握度更新及学习日志 | 复用选择题与复习路径。诊断置信度和练习掌握度分开验收。现有匹配逻辑无法直接挑选不同难度的图动画 |
| 展示和判分 | [课程内容服务](/Users/allen/Projects/mindforge/app/services/lesson_service.py#L82)可承载讲解。[诊断提交](/Users/allen/Projects/mindforge/app/api/v1/diagnostic.py#L1027)的新版路径把标量交给[冻结题面判分](/Users/allen/Projects/mindforge/app/services/diagnostic_presentation_service.py#L659)。[旧路径](/Users/allen/Projects/mindforge/app/api/v1/diagnostic.py#L1505)缺可判答案时会返回错误 | 选择和数值题走原生路径。扩展图状态展示、结构化提交和服务端判分。开放解释先保留为反馈材料，避免生成虚假负证据 |

## 共用模型的边界

建议以 `cs6601-search-s7` 标识“能判断重开后何时更新后继”。图、操作步骤、提示和复测是这个 Topic 的不同活动。避免每张图新建一个 Topic，也避免把个人掌握度写入内容元数据。[诊断置信度主键](/Users/allen/Projects/mindforge/app/db/postgres_migrations.py#L1077)由学生、Topic 和发布版本组成，没有课程维度。共用同一 ID 会在同一版本共用置信度。

| Topic | 推荐的直接证据 | 需要保留的教学信息 |
|---|---|---|
| S5 | 新入队集合、下一出队节点 | 区分遗漏候选和排序错误 |
| S6 | 直接后继的新旧 g、未受影响节点的值 | 识别把更新一次传播到整条路径的误解 |
| S7 | 重开 A 前后及再次展开后的 g(G) | 区分找到更便宜路线、重新入队和再次展开 |
| A3 | 当时的 f、最终实际代价、计算用项 | 数值错误先追问用项，再区分算术、读图和重复计入 h |

[操作页](/Volumes/ExternalSD/projects/visualization_courses/OMSCS/CS6601/operations/index.html#L186)保存展示文字和判分代码，[A* 页](/Volumes/ExternalSD/projects/visualization_courses/OMSCS/CS6601/astar/index.html#L45)也使用浏览器会话存储。旧记录可用于设计测试，不宜直接回填平台掌握度。

原始分项答案只在请求内瞬时处理。活动记录仅允许保存经数据政策核准的脱敏派生信息，如题目版本、图实例标识、步骤编号、提示状态、复测标记和唯一提交号。服务端按固定图和规则重算结果，即时返回分项反馈。每个独立评分机会只向平台提交一次主 Topic 证据。演示、提示后重试和重复请求不重复计分。先在独立试验记录中验证，暂不修改平台题型约束。

## 导入前的两个阻塞点

1. [主题地图第 14–17 行](/Volumes/ExternalSD/projects/visualization_courses/OMSCS/CS6601/搜索主题地图.md#L14)中 A2 行混入 S5，S6、S7 重复，A1 行残缺。建议恢复 A2 的 A1 计算先修，再核对 S5 是否属于硬先修。导入前检查列数、唯一 ID、缺失引用和环路。不能直接截取 S5–S7，否则会丢掉 S1、S2、A2 等依赖。
2. [题库选择](/Users/allen/Projects/mindforge/app/services/diagnostic_engine.py#L93)在修订题库非空时优先使用该库，[诊断作答外键](/Users/allen/Projects/mindforge/app/db/postgres_migrations.py#L1046)也指向修订题库。试点须验证当前发布版本、课程可访问性、题目可选性和提交成功。只检查导入条数不足以证明可用。

## 复核结论与第 0 阶段

**基线核验。** 用 git show 读取固定提交 `a34c5d9e833fe677970e5156e9a49184c67aba07`，未切换或清理工作区。下列行号以该提交为准。

- **基线差异**　diagnostic_engine.py 第 444、476、712、797 行确认选题、主课程过滤、知识前沿和作答处理。真实字段名为 topics.course_id。工作区新增确认题与题图可用性过滤，固定版本不能依赖这两项。图题须另验缺图行为。
- **参数校准**　诊断的 DiagnosticConfig.propagation_decay 默认 0.5。FIRe 的 [更新逻辑](/Users/allen/Projects/mindforge/app/services/fire_scheduler.py#L136)跳过权重低于 0.05 的祖先，其余祖先的掌握度增量为表现分 × 隐式权重 × 0.6 × 0.1，结果封顶 1。达到表现阈值且已有复习日期和正间隔时，间隔另增原间隔 × 权重 × 0.2。仅调 0.6 无法改变延期。先测真实依赖边是否代表实际练习，再决定是否按课程配置这两项。课程整体深度不足以证明某条边应获多少信用。
- **存储边界**　迁移定义中的 topics.metadata 与 task_completion_receipts.response_json 均为 TEXT。后者以 task_id 为主键，用于任务完成回执，不能充当逐次作答历史。草稿恢复范围见下节。
## P0 实测结论（2026-12-08）

**修复前的历史对照。** git archive 导出上述固定提交，使用项目虚拟环境及全新本机 PostgreSQL 临时库，逐用例建独立 schema 并运行基线迁移。未访问线上数据，临时服务已停止。结果只适用于该基线和测试配置。

- **数据库通过，扩展受限。** 系统目录确认 topics.course_id 外键、slug 唯一、course_topics 双列主键、置信度三列主键及上述两个 TEXT 字段。questions_revised 限四种题型，诊断引用修订题库，同会话同题唯一，且强制 student_answer IS NULL。禁止把原始答案改存日志、收据或其他字段。CS 新增 metadata 只放展示说明与资源引用。交互类型由题目定义管理，课程级 FIRe 参数待 P3 证明必要后使用独立配置。
- **任务结算通过。** tests.integration.test_task_completion_postgres_real 共 22 项通过，其中 8 项连接目标校验、14 项真实数据库测试。涵盖并发重复、结算重放、掌握度更新后、XP 更新后及写收据前故障回滚。
- **现有课程草稿测试通过。** frontend/tests 下 lesson-checkpoint、learn-recovery、question-widget-draft 三组 Node 测试 109 项通过。网页使用 sessionStorage 同标签恢复，原生桥由测试替身模拟。没有证明关页后恢复、真实设备恢复或 S7 新题型恢复。不能依赖浏览器关闭事件结算。
- **原基线诊断事务失败。** [提交路径](/Users/allen/Projects/mindforge/app/api/v1/diagnostic.py#L951)先提交判分，再[传播证据](/Users/allen/Projects/mindforge/app/api/v1/diagnostic.py#L849)。在单题普通诊断路径对 process_response 入口注入异常，重试后计数如下。正常对照的会话已结束。本次只验证即时重试，未验证后台修复。

| 场景 | 首次 HTTP | 重试 HTTP | 作答 | 置信度 | 覆盖 |
|---|---:|---:|---:|---:|---:|
| 正常 | 200 | 404 | 1 | 1 | 1 |
| 传播前异常 | 500 | 409 | 1 | 0 | 0 |

## P0 放行记录（修复后）

**本地门禁通过，可以启动 P1。** [诊断提交入口](/Users/allen/Projects/mindforge/app/api/v1/diagnostic.py#L951)以单事务包住旧版与冻结题面版的判分、计数、证据传播和会话结算。传播抛错时整体回滚。完成传播后，若仅对外展示内容校验失败，保留完整结算并返回安全错误。未增加表、队列或原始答案存储。旧版本已经产生的半提交数据未自动修复。

| 门禁 | 实测结果 |
|---|---|
| 两条提交路径各自的三种场景 | 6/6。两题会话，传播入口异常或写入置信度后异常均返回 500，作答、置信度、覆盖均为 0，计数恢复。重试 200 后三表各 1 条。正常成功后重复提交 409，错误码 duplicate_diagnostic_submission，计数和分数保持不变 |
| 任务结算套件 | 22/22，含 8 项连接校验与 14 项真实 PostgreSQL 用例 |
| 冻结题面 API | 17/17。更新一项旧契约，传播失败后须回滚且允许重试。保留响应安全检查 |
| 浏览器草稿相关套件 | 当前工作区 109/109，无跳过 |

固定提交加本次补丁、含用户本地改动的工作区分别通过 45 项后端测试。新版在临时 schema 应用测试用 S0 定义，模拟 R2 路由开关，实际执行冻结题面、判分和数据库写入。未验证线上部署或开关。临时库已停止。

[独立回归脚本](p0_diagnostic_probe.py) 与 [项目内测试](/Users/allen/Projects/mindforge/tests/integration/test_diagnostic_atomicity_postgres_real.py) 等价。按 tests/integration/test_task_completion_postgres_real.py 文件头准备专用隔离库和环境，使用项目 Python 运行 unittest 模块 tests.integration.test_diagnostic_atomicity_postgres_real。无专用库导致的跳过不计通过。独立脚本可放入已修复的 MindForge 根目录运行。

## 第一阶段的证据契约草案

以 S7 一次独立判断为单位。以下为拟议业务字段，尚非现有 API 或数据库列。

| 层 | 最小内容 | 约束 |
|---|---|---|
| raw_submission | attempt_id、opportunity_id、题目与图版本、四项原始值、提示与反馈事件、提交时间 | 服务端绑定学生、发布版本、题目实例与机会。草稿恢复沿用原机会。增加 transfer_of_submission_id，区分空值和零。仅请求内瞬时处理原值，禁止在诊断侧持久化 |
| 判分与 misconception_tags | grader_version、规则版本、逐项结果、候选错因、依据字段 | 后端根据冻结题面和版本化规则复算。前端采集并展示。仅用合成样例回放规则。真实原始答案不可回放，派生标签留存须另核数据政策 |
| mastery_evidence | 主 Topic、opportunity_id、assisted、是否计入、原因、可空的二元判断 | 同一机会至多一次计入。辅助状态由服务端事件确定。暂不向现有引擎传入部分分数 |

**建议用首次独立判断结算，错因可继续追问。** 仅适用于四空均明确要求、题面完整、提交有效且无辅助的 S7。将一次观测解释为本题表现，不能凭一次错误断言具体误解。以下规则待 P3 校准。

| 情况 | 证据及后续行为 |
|---|---|
| [2,8,6,8] 全对 | 一次正向 |
| [2,6,6,8] 或其他核心判断错误 | 一次负向，前者追问是否混淆重开与再次展开 |
| 单空非预期错误 | 客观可判则一次负向，错因未知，先核对读图与计算。若题面、格式或评分规则异常则不计分并单独统计 |
| 多空错误 | 一次负向，按首个错误步骤给反馈，避免重复扣分 |
| 提示后改对、退出未换图、同图重试 | 首次有效独立结果保留，退出不追加惩罚。没有独立提交则无证据，另统计未完成率 |
| 换图 | 新机会、新题 ID，关联原提交。独立判断单独计入，不承诺正负权重相抵 |

如题面提供提示，提示前必须先确认服务端已结算独立提交。若暂不支持该流程，S7 仅作教学，另用原生题复测。建议分别统计首次失败者和成功者的迁移完成率，监测选择偏差。

## 第二至第五阶段与拟议验收门槛

以下为待执行测试。数值用于检验实现与隔离，不能证明学习效果。

2. **隔离导入**　补齐先修闭包。重复 ID、缺失引用、环路、无意跨课边均为 0。验证实际选题与提交，记录固定版本和题库快照。
3. **原生题测试**　固定时钟和题池，覆盖全对、前置薄弱、仅 S7 错、无关模块对照四组。逐步核对直接证据、传播方向、推荐快照和复习日期。无关节点变化为 0，重复应用新增任务为 0。给定祖先权重 0.5、原间隔 10 天、已有复习日期、表现 1、初值 0.4，预期掌握度 0.43、间隔 11 天。另设低于阈值的表现，预期不延期。对照关闭隐式信用的离线计算，列出仅靠传播跨过掌握阈值或获得延期的节点，逐项复核未实际练习的先修能力。检查推荐优先前沿、为空回退缺口、最多五项。记录选题随机回退，避免误认成难度匹配。
4. **S7 多字段题**　只做四字段和后端确定性规则。验证上述两组输入、换图、提示后重试、重复请求、恢复草稿、基于合成样例的判分版本重放。每次机会计入 0 或 1 条，重复证据为 0，同版本合成样例重放分项结果完全一致。暂不建设通用轨迹判分引擎。
5. **数学回归**　以同一提交的数学测试为对照，新增失败为 0。另验同账号跨课程操作对数学置信度、任务和复习日期的意外写入为 0。合成画像只能验证规则，难度分级与误判率仍需真人试学。


### P3 负向误伤对照

[负向传播](/Users/allen/Projects/mindforge/app/services/diagnostic_engine.py#L272)沿先修指向后继。固定版本还需单独隔离其他关系与冲突提示。先只建 S6、A2 → S7 → 合成后继。S7 独立答错后，S6、A2 的置信度变化须为 0。另将后继置于有独立通过记录且接近阈值的状态，检查是否因一次 S7 失误被降级或加入补习。再让 S6 答错观察 S7。分别记录传播量、跨阈值次数和错误推荐次数，非目标已掌握能力误降级与误推荐目标均为 0。与禁用传播的对照比较，再决定是否调整参数。此组尚未执行。
