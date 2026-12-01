# 当前任务

最后更新：`2026-12-01`

本文件只维护**当前执行顺序与执行者边界**。已经成立的事实写入 [`state.md`](state.md)，稳定产品 contract 写入 [`spec.md`](spec.md)，视觉 / 交互 contract 写入根目录 [`design.md`](../../design.md)，重要 rationale 写入 [`docs/decisions`](../decisions/)。

当前目标：Profile v1 / Author Identity v1 的代码闭环已经成立；下一步完成生产 migration / smoke 与真实设备验收，再恢复真实校园内容生产。

执行者约定：

- **GitHub Agent**：适合 contract、数据模型、API / state seam、无主观性的结构改动、test / CI、code review。
- **本地 Agent**：适合需要真实浏览器 / DevTools / 3D 场景 / 鼠标轨迹 / 真机 / Cloudflare 凭证的实现与验收。
- **人**：最终判断 UI 手感、内容质量、真实 Place / Anchor 标定和取舍。

## P0：统一 Spatial Discovery 与内容层级

### A. GitHub Agent 可直接完成

- [x] 普通用户页面彻底退出旧 `HighlightLayer / ForumPost` 交互；旧 Highlight 仅保留在 `?admin=lab`。
- [x] 普通用户 Dock 增加一级「校园故事」入口，直接打开全校园 Published Story Feed / Detail。
- [x] Place 点击取消隐式 camera focus；点击只打开当前 Place 内容，显式「飞到这里」才使用保存的 camera pose。
- [x] 已补 `web/scripts/public-ui-contract.test.mjs`：机械断言旧 Highlight 仍只挂在 `?admin=lab`、Place / 单 Story Anchor 点击不触发隐式 camera focus。
- [x] Story Anchor 使用最小 shared view state / command seam，并回放最新 Pin 状态，避免 runtime 订阅竞态丢点。

### B. 本地 Agent 更适合完成

- [x] **Story custom Anchor 场景可发现性**：已发布 custom Anchor 已投影为轻量 Story Pin；只消费 Published Story，不暴露 draft / pending revision；生产截图已确认 Anchor Pin 可见。
- [x] **Anchor clustering**：按屏幕空间聚合 Story Anchor，固定起始参数 `56px`；Place 使用独立投影层，不被 Story cluster 吞掉。
- [x] cluster 点击：显示“这里有 N 段记忆”的 Glass Peek；当前未做自动 focus / zoom 拆分，保留显式「飞到这里」语义。
- [x] Story Anchor Pin 点击：直接显示 Story 轻预览（cover / title / author / memoryTime / 摘要）+「飞到这里 / 阅读全文」，不增加“看图文”按钮。
- [x] Place Peek / Feed 收敛为一个容器：点击 Place 后直接显示 intro + Story；没有 Story 时提供自然 empty state +「留下故事」。
- [x] 普通用户路径已无“看点位图文”“收起图文”“完整社区”旧交互；这些文案仅保留在 Admin Lab `HighlightLayer`，并由 source gate 防回流。

### C. 人验收

- [ ] 同一位置只需要一次点击即可看到内容；不会“点一下飞、再点一下看图文”。
- [ ] 没有 Story 的 Place 看起来像产品 empty state，而不是开发占位页。
- [ ] 30+ custom Anchors 的场景仍可读，不被 pin 淹没；Place 始终优先。

## P1：材质系统落地

稳定设计 contract 已写入 [`design.md`](../../design.md)：`Scene → Glass Chrome → Paper Content → Focus Sheet`。

### A. GitHub Agent 可直接完成

- [x] 审计 `web/src/styles/system.ts`，把含义混杂的 surface primitive 按 Glass / Paper / Focus Sheet 重新命名或拆分；不改视觉数值前先消除语义混乱。
- [x] `public-ui-contract` 已机械化“普通用户不显示 Admin Lab controls / 旧 Highlight 不进生产”：生产忽略 `?ui=dev` 与历史 localStorage dev 模式，实验 UI 仅由 `?admin=lab` 开启；development 仍保留 `ui=prod/dev/auto` 调试。

### B. 本地 Agent 更适合完成

- [x] 将 Place / Story / My Stories / Composer 等业务组件中散落的 Paper / Glass / Focus 基础样式迁回 `glassSurfaceClassNames` / `paperSurfaceClassNames` / `focusSurfaceClassNames`；未新增第四套 surface recipe。
- [x] 做 Glass Peek → Paper Feed 的 **solidify transition**：同一容器 `420ms ease-out` 从 translucent 过渡到 solid，不叠第二个 modal。
- [x] 收敛 Paper UI：My Stories / Feed 已改为 typography、留白、hairline 为主，减少卡片套卡片。
- [x] 收敛背景层级：全屏遮罩不再使用 blur；Glass primitive 调整为 `8/4/8px`，Paper sticky 为 `4px`，Focus backdrop 不再 blur。
- [ ] 逐屏调 Place Peek、Story Feed、Story Detail、My Stories、Composer 的 blur / dim / opacity，必须在真实校园背景上验收；Anchor Pin 已截图确认，Peek 点击与逐屏细节仍受 CUA WebGL 自动化超时阻塞。

### C. 人验收

- [ ] Glass 只承载短暂空间控制，长内容不会被迫在复杂背景上阅读。
- [ ] Paper 出现时像“内容从场景中展开”，而不是突然跳到另一个 SaaS 页面。
- [ ] Story Feed 背后校园仍然明显可辨；Composer 可以更聚焦但不把场景糊成纯色。

## P2：Profile v1 / Author Identity v1

### GitHub Agent

- [x] 将“账号”入口收敛为一个 Focus Sheet：头像、昵称、可选校友身份、登录邮箱、退出登录；改邮箱在同一 Sheet 内切步骤，不叠第二层 modal。
- [x] 昵称继续使用现有 `displayName`，允许重复；`userId` 仍是稳定业务 identity，email 仍只作为登录 identity。
- [x] 增加可选、用户自述的校友身份：入学年份、毕业年份、学院 / 系、专业；不做学校认证，不填写时完全不展示。
- [x] 增加头像上传 / 更换 / 恢复默认；头像对象绑定当前 user 的独立 R2 prefix，并由服务端确认对象存在和 content-type。
- [x] Profile contract / service / D1 repository 形成独立 seam；关键约束有 schema / unit test。
- [x] Public author summary 统一为 `userId / displayName / avatarUrl / optional alumniIdentity`；Story 与 Comment 使用同一 contract，公开头像只返回受控 API URL，不暴露 R2 object key。
- [x] 校园 Story Feed / Detail、Place / Story Anchor / cluster 与 Comment / Reply 已消费同一 Author Identity；校友身份为空时不额外展示。
- [x] Profile 已说明校友身份为本人自述，并可能展示在公开 Story / 评论旁；本阶段不增加公开用户主页。

### 本地 Agent + 人

- [x] `0004_user_profiles.sql` 已在生产 migration ledger 中；检查时生产前端 bundle 与本地 `dacf744` 构建一致，Profile API 匿名请求返回 401。
- [ ] 部署并验证后续 Author Identity 代码，确认实际生产版本和部署状态。
- [ ] 生产真实 smoke：校友身份填写 / 清空 / 恢复及 QQ → Gmail → QQ 改邮箱、同一 User / 当前 Session 保持已通过；仍需验证昵称修改、头像上传 / 更换 / 恢复默认、其他 Session 失效、新邮箱重新登录同一 User，以及公开作者信息同步。
- [ ] 真实校园背景下验收 Profile Focus Sheet 与 Author Identity 的信息密度、移动端滚动和长学院 / 专业文本截断。

## P3：首批真实 Place 与 Story（暂缓内容生产）

当前先不推进内容创作；Profile / Author Identity 的生产 smoke 与产品基础能力完成后再恢复。

### 本地 Agent + 人

- [ ] 创建约 5 个正式 Place，若水广场优先；随后图书馆、操场、食堂等。
- [ ] 每个 Place 人工标定 marker / camera pose / intro / sort order，不虚构坐标。
- [ ] 准备真实照片和文案，围绕若水广场先生产一组代表产品气质的 Story。
- [ ] 完整跑一次真实内容链路：upload → Draft → submit → review / calibration → publish → Spatial Pin / Place Feed → Detail → 回到这里。
- [ ] 再扩到其余首批 Place，避免公共入口为空。
- [ ] 用真实内容检查卡片裁切、TextCover、标题 fallback、memoryTime 与图文密度。

## P4：生产 / 真机验收

### 本地 Agent

- [ ] 生产真实验证改邮箱：旧 / 新邮箱 OTP、QQ → Gmail → QQ、当前 Session 保持及同一 User 已通过；仍需验证其他 Session 失效和新邮箱登录同一 User。
- [ ] iPhone Safari：viewport、safe area、横竖屏、Place / Anchor / cluster、rotate、pan、pinch、Bottom Sheet 与 3D 手势冲突。
- [ ] Android Chrome 与 iPad / 触屏核心链路。
- [ ] production acceptance：OTP、Draft 恢复、上传、thumbnail derivative、Review、Revision、My Stories、Like / Comment、空间返回、Profile、Author Identity、API / 图片 / 模型失败、Pages / Workers / D1 / R2 / SES。
- [x] 空间 Pin 投影修复已部署最新 Pages（`e6adadf5-9a70-4851-b6a1-4349e2e6f281`，commit `0f2c931`），并核对 `ruoshui.tazdingo.net` 200、远端 bundle 与本地构建一致、公开 spatial-anchor API 返回 1 个 Anchor；修复后的 Pin 位置仍待真实浏览器人工复核。

### 人

- [ ] 找少量真实校友做可用性测试；重点观察他们是否理解 Place / Story Anchor / 校园故事三个发现入口，以及投稿阻力。

## 已经完成，不再重复实现

- Email OTP / User / Session / 改邮箱代码；腾讯云 SES 真实 OTP smoke 已通过。
- D1 `0000–0003`、R2、Worker、Pages 生产主路径。
- Story Draft / media / autosave / custom Anchor Editor / Review / Revision / Published read。
- Place API / Admin Place Console / camera pose / ambient focus。
- Story Like / Comment / Reply / moderation。
- My Stories / owner media preview。
- thumbnail derivative + Loading。
- 旧 Forum 写路径与匿名 generic upload ticket 已关闭。
- 正式模型为完整 Single SOG；Streamed SOG / Perf HUD 仅实验入口。

## Later

- 多地点 Story；Anchor → Place 晋升机制。
- 用户公开主页，以及校友身份在公开作者页中的更完整展示。
- QQ / 微信 OAuth、收藏、关注、私信、通知中心。
- 完整 User Ban / RBAC、评论图片和复杂 moderation。
- Story 搜索、复杂筛选、推荐算法。
- 校园外围 skyline / 粗模与更精细 X/Z navigation bounds。
- Streamed SOG / progressive rendering 的重新评估。
- D1 分页、索引、R2 孤儿对象清理和更完整媒体治理按真实规模补齐。

训练、旧 progressive runtime PoC 和旧 ForumPost 交互不再进入当前产品任务池。