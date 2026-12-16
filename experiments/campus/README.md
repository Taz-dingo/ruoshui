# 若水路 · 东段树荫至若水广场

**重建基建统一入口**：[reconstruction/README.md](reconstruction/README.md)；使用 `reconstruct.py status` 查看实际候选与历史状态，再调用素材检索、几何求解及独立校样工具。

**重建目标：晋陵北路 200 号老常州校区正常维护时期，以 2023 年及以前影像为准。** 2025 年 7 月五向航拍仅用于结构测量（道路、建筑、树带范围、旗台）。不得把荒草、草坪缺口、铺装退化或弃用状态带进维护版。用户确认东西两侧有可通行铺装，草坪规整。以同一累计母场景验收全校体量与精修片区，以下旧版工程只作输入和追溯。网络图只作本地比对，不嵌入工程、Git 或发布包；公开实拍限用户授权的自有素材。

## 统一母场景（当前）

**当前打开 `outputs/campus/integrated/campus-12.blend`。** `campus.blend` 是追加运动区前保留的基线，不是另一份成品。 从仓库根执行，Blender 5.2。已有母场景时只需运行验证和所需相机；重建命令会写入 `integrated/`，不会保存任一上游文件。仓库不包含本地 `.blend`、OSM 数据、原片或视频。保持本地使用，不把含第三方数据的工程或参考图上传。地图数据 © OpenStreetMap contributors，ODbL 1.0。

```sh
d=outputs/campus/integrated
blender -b outputs/campus/houde-detail/campus-southeast-candidate.blend --python-exit-code 1 -P experiments/campus/integrate.py
blender -b "$d/campus.blend" --python-exit-code 1 -P experiments/campus/verify_integrated.py
blender -b "$d/campus.blend" --python-exit-code 1 -P experiments/campus/render_test.py -- "$d/aerial-new" --device METAL --count 1 --photo --width 1920 --spp 24 --camera 'Campus aerial' --ev .05
blender -b "$d/campus.blend" --python-exit-code 1 -P experiments/campus/render_test.py -- "$d/plaza-new" --device METAL --count 1 --photo --width 1680 --spp 32 --camera 'Plaza and Yingcai' --ev .65
```

- **来源与替换**：直接以 `houde-detail/campus-southeast-candidate.blend` 为底，保留厚德楼 1419 件与卓越楼 1108 件，未重建。依赖的两个上游本地构建记录在 `outputs/campus/{zhuoyue-detail,houde-detail}/replacement.json`。自 `terrace-study/square-2023.blend` 追加真实对象及共享网格，不链接原场景；06–11 分组为广场、东段、植被、摄影日照、英才楼、工程训练中心。保留白模底板为唯一示意基面（板顶 -0.03 只为露出铺装），不导入局部地面、体积盒、重复南路和局部代理楼。替换原旗台、旗杆、升旗区、东西铺装、东路 982362780 三段、790 主体与屋顶、788 主体，保留并修饰 791/792 未核名庭院结构。修剪冲突植被、路缘和横路端点。详单在 `integration.json`，重开校验后 `verification.json` 另含两个源工程 SHA256。
- **坐标**：按两份场景实查的旗杆、台面中心 (147,-36) → (150,-42)，仅平移 (+3,-6,0)，不缩放、不旋转、不重设高程。白模台 XY 范围与平移后相同，为共同来源而非独立实测。东段局部轴平行 X，白模道路约 +0.47°；X≈172/323/444/495 的白模中线分别比平移后道路偏北约 6.57/7.78/8.74/9.21 m。保留正对旗台的视线，未把东门说成已配准。替换段的四处横向端点、南缘短接路和转弯宽度仍为视觉接缝。只检查了指定接口和边界，不保证每个树枝或构件无穿插。
- **南侧**：英才楼约 X59–183、Y−181–−97；`yingcai-S/E`、2023 庭院与立面、227 局部点云区分西端约 Z33–34 的塔体与东部 Z26–27 的楼梯突出部。通信塔放在西端是视觉候选，塔架高度、楼名朝向、南翼、窗列、外机和连廊非实测。工程训练中心暗屋顶与西侧连体约 X180–234、Y−120–−66，与底稿范围 X179–243、Y−120–−71 不重合；按跨年控制点和 `training-S/E/N` 优先保留两栋间隙，非轮廓认证。2023 航拍仅比对视觉与结构，未恢复废弃杂草。高程、真实净高和墙面自动拟合均未启动。
- **验收**：主工程 8181 个对象。重开核对原两楼的未变换网格顶点和对象局部变换、唯一旗杆和光源、12 栋宿舍、道路接合及旗台构图。首版小样修正了运动场侧裁切、书山路侧铺装与训练中心交叠、东段一处约 1.75 m 接缝。`final-{aerial,plaza,south,avenue}/0000.png` 为同场景鸟瞰、广场斜侧、南部组团、树下望旗台。其余大部分楼体仍为白模，校园边缘与天际线尚不完整。

### 第 12 集合：西北运动区与楼名注记

```sh
d=outputs/campus/integrated
# 仅首次追加，已存在 campus-12.blend 时跳过第一条
blender -b "$d/campus.blend" --python-exit-code 1 -P experiments/campus/append_sports.py
blender -b "$d/campus-12.blend" --python-exit-code 1 -P experiments/campus/verify_integrated.py
```

只使用本地 `sports-detail/sports-collection.blend` 和 `replacement.json`，不载入旧整场候选。按 13 个明确 ID 替换，追加 668 个对象、一个 `Northwest context` 相机，共 8837 件。复核 6 块排球场、10 块篮球场、3 块网球场、1 个泳池及原场景检查，详见 `verification-12.json`。运动场线宽、看台尺寸、树位和水色仅为维护期示意。当前校样 `rev12-{Campusaerial,Northwestcontext}/0000.png`。

新增校友图只有聊天转述，原图未落盘，年代未核实。南上北下手绘图只作历史关系与别名依据；近垂直北上航拍只辅助核对屋面、树带、花海环路；实体总图不猜模糊文字。对象/集合保留数值 ID，追加一教＝为学楼、二教＝厚德楼、一食堂＝河苑、二食堂＝海苑。英才 A/B、为学 A/B/C/D 为组级信息，未分派楼翼。礼堂在图书馆北、浴室在礼堂和河苑之间、后勤楼在排球场北、驾驶培训中心在工程训练中心与卓越楼之间，暂不指定轮廓。采供部按转述为河苑东、游泳馆西，但现有模型的泳池在河苑西侧，游泳馆和泳池是否同指、方位如何转换均待核；不据此调整几何或定名。

## 影像依据与可信度

- 高：自有 2023-05-23 P1045853/54/55，东段朝西，双排梧桐、白涂树干、蓝底灯杆、侧旗、四面台阶正对路轴，视频和照片画幅不同。P1045849 低角度横看草坪，证实修剪整齐、方灯有菱形装饰，不能单凭它推断灯距。P1046036 只用于核对路缘。机位均非测绘控制点。
- 高（布局）、中（年代）：[学校若水广场专题](https://www.hhu.edu.cn/2012/0617/c322a1824/page.htm) 记载 2003 年建成、东西轴线、宽大草坪。实际检查三张图：文件日期字段分别为 2008-10-22、2006-11-21、2008-10-30，不等同确切拍摄日。首图从草坪看喷水区，中央有交错踏砖，背景可见图书馆；夜图看喷泉和远处旗杆；末图为题石。未据此推断 2023 年喷泉开放或新增题石位置。
- 中高：[卢利栋 2023-08-31 离校组图](https://www.imlld.com/2023/hhuc-old-campus) 旗台正面远景可见草中间隔踏砖、草坪灯与树带；英才楼与通信塔同框的斜视图可见粉色铺装、四向台阶、石栏。朝向结合航拍判断，砖块数、材质颜色不是实测。
- 排除：[学校列表](https://www.hhu.edu.cn/185/list.htm) 显示 2015-09-01，但[当前图库](https://www.hhu.edu.cn/2024/1226/c185a297648/page.htm) 实际为湖岸、蓝跑道、新馆前“上善若水”地字等新校区场景，不能按日期套用；列表另有江宁标题与常州摘要混用。标注 2012 的 7021×5558 规划图实为金坛，整个 `excluded-new-campus/` 不用。[搜狐 2019](https://www.sohu.com/a/294562659_407287) 混合多个校区，只看本地核实的亭子及夜喷泉，不能据此认定 2023 年开喷。白杨成行指广场描述，并非把道路梧桐换成白杨。

- [2018 青果巷](https://www.sohu.com/a/236033050_456178) 以梧桐道秋景核对分枝、正面旗台核对平整草地与反向树带，不移植秋色。2008 基建处调整方案仅核对方位，不套用中心环形规划。素材索引在本地 `outputs/campus/refs/web-2026-12-14/sources.md`，以末尾修订为准。视频 BV1Hm4y1v7Jz 的 76/84/88 秒见东西铺装、广场南侧和两黑顶楼；BV1Tu411W7kb、BV1u4411U7af 片头证实旧门外观，不能作为广场尺寸依据。BV1To4y1F7z7 与本地素材是否重复仍未确认。

## 全校体量白模（独立、本地）

```sh
py=outputs/library/env/bin/python
uv pip install --python "$py" defusedxml==0.7.1
"$py" experiments/campus/massing_data.py
blender -b --factory-startup --python-exit-code 1 -P experiments/campus/massing.py
```

只读已有 `named-survey/locations.json`、`campus-sfm-expansion/oblique` 的 227 张局部解算、`terrain-survey`、原 87 个机位与本地 OSM 快照，不重跑摄影测量。产物 `outputs/campus/massing-227/` 与 205 张版 `massing/` 分离。© OpenStreetMap contributors，ODbL 1.0；轮廓、底图、衍生模型与渲染只留本地，不进入发布包。

- `campus.blend` 中 54 个候选建筑轮廓并不等于 54 栋已核实建筑。34 个具名组件来自校友定位索引，20 个未核名只标数字 ID。宿舍北至南，各排西至东：2/6/10/14、3/7/11/15、4/8/12/16。两餐厅分别为河苑与海苑。工程训练中心和卓越楼以最新两张校友图为准；无其他楼号推断。
- 具名轮廓使用现有样本文件的 XY 和候选局部 Z，保留 OSM ID、样本数和多标高；未核名轮廓只做局部聚集筛选。米黄色为无可靠带的 8 m 绘图占位。白色也不代表屋顶已确认。英才楼取跨年北翼带，厚德楼及卓越楼分层示意，厚德楼椭圆顶依斜拍近似，未自动拟合墙面。GPS 配准残差约 2.1 m；轮廓和围合关系仍需逐楼检查。
- `Site extent` 是展示底板，墙体裙边向下延长到 -3 只为示意。隐藏底板，打开 `05 · 局部地面参考 / 无外推` 可检查原 842 顶点、1394 三角面的 IDW 参考。14 处地面样区，分区留出 RMS 0.497 m；仅 5 个组件附有中心插值 `ground_z_IDW`，其余为 unsupported，尤其北区宿舍；不补洞、不计算净高。

## 广场局部校正

```sh
outputs/library/env/bin/python experiments/campus/terrace_check.py
blender -b outputs/campus/maintained/maintained.blend --python-exit-code 1 -P experiments/campus/terrace_study.py
d=outputs/campus/terrace-study
blender -b "$d/square-2023.blend" --python-exit-code 1 -P experiments/campus/render_test.py -- "$d/oblique" --camera 'Square oblique' --photo --width 1440 --spp 32 --count 1 --device METAL
```

第一条仅复核本地 `crossyear-landmarks` 两份点云和已审定角色，不重算配准。控制/留出 RMS 1.834/2.174 m，留出非盲选。台区高度中位相差约 2.2 m，不据此调整台阶。后两条从维护版单独生成西草坪和斜侧校样，移动占位树带让开草坪，不按镜头隐藏树。依据正面与斜侧照区分短圆灯和方灯、实心阶侧与栏杆空隙；以旗杆为相对原点，英才楼主翼与屋面突出部约 22–23/26–27 m，仅为背景轮廓，塔高、楼间距、窗列和植栽未测。工程训练中心名称依据更新的校友图，原始 small/large 控制点 ID 不变。

## 正常维护版（基础）

先按下文生成原始 `approach.blend`，不要从含弃用后植被的 `square.blend` 加工。以下命令生成独立目录 `outputs/campus/maintained/`，保留旧版。`render_test.py` 要求输出子目录不存在，避免混入旧帧。

```sh
d=outputs/campus/maintained
blender -b outputs/campus/avenue/approach/approach.blend --python-exit-code 1 -P experiments/campus/maintained.py
blender -b "$d/maintained.blend" --python-exit-code 1 -P experiments/campus/render_test.py -- "$d/plaza" --device METAL --camera 'Plaza approach' --ev 1.95 --count 1 --width 1920 --spp 48
```

- 2023-04-30 自有 P1033696 从东段望向旗台，前景有沥青接缝、偏右井盖；同日 P1033709 草坪低角度可见踏砖、矮灯。结合学校首图和 2023 离校照，东接连续粉色铺装，西往喷泉一侧用成对浅色间隔踏砖。旗台及红旗以维护期照片为依据，旗面为静态褶皱。灯位、井盖位置、间距和路径长度均为估算。未添加未经核实的横幅文字、草坪缺口或临时设施。
- `May still` / `May road detail` 参考自有 50 mm 静帧；`Plaza approach` 参考 P1045853，66 mm 是构图估算而非视频 EXIF；`West lawn` 是反向检查踏砖的试拍，不冒充照片精确机位。`Exit walk` 保留旧动画供控制实验。照片只用于观察，不作纹理。道路以外楼群、树位、实际人流尚未重建。

### 维护版短片与发布验收

```sh
d=outputs/campus/maintained
blender -b "$d/maintained.blend" --python-exit-code 1 -P experiments/campus/render_test.py -- "$d/walk" --device METAL --first 49 --count 96 --width 1280 --spp 18 --steady --shutter .35
outputs/library/env/bin/python experiments/campus/finish.py "$d/walk" "$d/release"
```

`avenue-24.mp4` 是原 16 秒镜头 2–6 秒区间，沿原轨迹去除侧摆与上下起伏，不是整段重渲。保留曝光曲线。逐帧 OIDN 后按前后双向光流及亮度一致性选择性混合相邻样本；遮挡/分歧处倾向保留本帧。无光流插帧。旧片按时间截取后仅重复帧以便同屏。原片/新片均解码并缩到 576×324，新片也隔帧按 12 fps 比较时，树冠/路面残差从 15.63/6.86 到 9.82/2.07，24 fps 连续帧为 7.41/1.68。含布景与光照变化，不作单变量结论。细枝遮挡和路面细纹仍可能跳动。

发布图使用 `--count 1`，`May still` 1920×1280、64 SPP、EV 3.26；`Plaza approach` 1920×1080、48 SPP、EV 1.95；`West lawn` 1728×1152、36 SPP、EV 0.12；`Plaza plan` 1280×720、24 SPP、EV 0.15。3:2 画幅须加 `--photo`。对照图左侧是自有 P1045854 和 P1045853 第 2 秒，右侧为近似复位校样，不是精确标定。

## 旧版独立校样与测量底稿

仓库根目录执行 `blender -b --factory-startup --python-exit-code 1 -P experiments/campus/avenue.py`（Blender 5.2）。输出 `outputs/campus/avenue/avenue.blend`、步行首尾帧及路牌侧视图。主相机高 1.62 m，向西走约 17 m，24 fps、288 帧，仅渲染静帧。路牌字形使用本机宋体，没有该字体时保留空牌。

- 若需重做底图，先完成 `experiments/library/README.md` 中的 sfm50，再用 `outputs/library/env/bin/python experiments/campus/map_flight.py "/Volumes/'w'"`。2025 年 7 月垂直航拍按平地近似拼接，2 px/m，坐标约沿图书馆测量轴；非正射测绘，尤其树冠和屋顶会有视差。
- 本地 2023 年 4 月东门段视频：P1032061 看双排行道树的分枝和白涂层，P1033141 看若水路牌与蓝底立杆，P1033697 看逆光树冠与远处开口，P1033704 看路缘和绿化。仅作视觉参考，工程不引用或分发视频。
- 用夏季树冠覆盖和春季地面视线做独立观感试验。路宽约 12 m、株距约 8 m、树形及路牌位置均为估算；红色挂旗是参考色块，不保证 2025 年仍挂着。尚未还原东门门体、广场外围、两侧建筑和完整通行路线。
- 若水广场以升旗台为中心，正对东段梧桐树夹道。参考 `101MEDIA` 的 DJI_0297/0298 垂直、DJI_0795 斜拍及 `102MEDIA` 的 DJI_0572/0329/0069 斜拍，估算十字台、四面台阶和方形铺装。位置取底图近似值并对中道路，尺寸、阶数、灯位及杆高未做测绘标定。`plan.png` 检查俯视形状。
- 2023-05-23 毕业视频 P1045853 和紧接着的 P1045854、P1045855 照片用于核对中轴和树荫开口。`plaza.png` 参考视频；`may.png`、`low.png` 按两张照片 EXIF 使用 50 mm、f/2.2 及 3:2 画幅，对焦距离暂估 34 m。两张静帧共享估算的低机位，改变仰角；视频焦距、树枝轮廓和日照为视觉近似。对照时关注升旗台在树冠开口中的位置、两侧灯杆遮挡及地面光斑，不复刻人群。
- 本地复核：`outputs/library/env/bin/python experiments/campus/compare.py "/Volumes/'w'/Photos/2023/05-23-2023"` 生成 `outputs/campus/avenue/comparison.jpg`（左为原片，右为对应渲染）。控制台输出侧面、树冠中央、广场开口、路面四个区域的平均灰度，只比较光影趋势，不用作对齐或真实感评分。
- 快速校样：在构建命令后加 `-- --proof`，只渲染低采样 `proof.png`，不覆盖已保存的工程。

## 连续试拍 · 从树荫望向升旗台

```sh
blender -b outputs/campus/avenue/avenue.blend --python-exit-code 1 -P experiments/campus/approach.py
bash experiments/campus/preview.sh
```

独立输出在 `outputs/campus/avenue/approach/`。`approach.blend` 保留原机位，新增沿路轴向西的 16 秒镜头（24 fps），约走 24 m 到树带边缘，不是东门到旗台的全程。地砖、草叶、石栏板和灯沿用于近处过渡。曝光随出树荫逐步下降。`view-*.png` 为四张校样；第一条命令加 `-- --scout` 只快速重渲四张，不写工程。

第二条命令需要 FFmpeg、libx264 和 ffprobe。从时间线每两帧取一帧实际渲染成 `walk.mp4`（576×324、12 fps、192 帧、无补帧、无音轨）。用于检查遮挡与曝光，不是高采样成片。

## 2025 广场局部测量校样

先完成图书馆 sfm50 和上述 approach.blend。`run` 必须是新的目录。使用 COLMAP 4.0 CPU 及原盘：

```sh
py=outputs/library/env/bin/python
root="/Volumes/'w'"
run=outputs/campus/joint
"$py" experiments/campus/square_views.py "$root" "$run"
bash experiments/library/reconstruct.sh "$run"
"$py" experiments/library/check_sfm.py "$run"
"$py" experiments/campus/square_check.py "$root" "$run"
blender -b outputs/campus/avenue/approach/approach.blend --python-exit-code 1 -P experiments/campus/square.py -- "$run"
```

87 张照片联合解算，保留图书馆 0330 基准。`square.jpg` 按广场地面展开五个方向，最后一格为中位合成与旧模型 5.2/9.5/16 m 参考框，不消除旗台自身高度造成的视差。手工读取十字台中心约 (150,-42)，与独立大道模型仅按一个点平移对齐，不能据此断言整条道路已精确定位。本次铺装区 37 点、台面区 21 点的高程中位数相差约 1.4 m；含栏杆与误匹配，不作实测净高。

`square.blend` 是单独的校样，不改动前一阶段的视频工程。`0795.png` 对照 `plates/101_0795.jpg`，`lawn.png` 检查正面台阶。相机背景依赖本地 plates。此 2025 单独校样含杂生植被，只可作结构对照，不是维护版的母场景。

## 同镜头渲染试验（Blender 5.2、M4 8 核 GPU、16 GB）

```sh
q=outputs/campus/quality
blender -b outputs/campus/avenue/approach/approach.blend --python-exit-code 1 -P experiments/campus/render_test.py -- "$q/base" --device METAL --count 9
outputs/library/env/bin/python experiments/campus/temporal.py "$q/base"
```

使用未创建的目录名。默认 49 帧起、24 fps、固定 6 SPP、576×324、OIDN、无快门模糊。CPU/Metal 真实三帧测试，后两帧中位约 1.87/0.60 秒；首次 Metal、首次启用模糊各观察到约 105 秒冷启动，勿算入稳态。使用 `--width`、`--spp`、`--raw`、`--steady`、`--lock-ev`、`--shutter` 分离变量。`temporal.py` 统一缩至 576×324，将相邻帧做光流补偿后比较灰度平均绝对差，包含遮挡与对齐误差，不是纯噪声或主观清晰度。

| 49–57 帧 Metal，未注明时只改一项 | 树冠残差 | 路面残差 | 热帧秒 |
|---|---:|---:|---:|
| 基线 |12.88|6.68|0.57|
| 隔帧模拟 12 fps |15.59|7.30|同上|
| 关 OIDN |34.25|35.95|0.61|
| 去横移/起伏 |13.25|6.54|0.61|
| 锁首帧曝光 |12.91|6.70|0.57|
| 0.5 帧快门 |12.82|6.50|0.64|
| 20 SPP |10.86|4.98|1.13|
| 960×540 |10.66|5.48|1.38|
| 960×540、16 SPP、稳机位 |9.88|4.36|2.41|
| 上项再加 0.35 帧快门 |9.84|4.34|2.74|
| 1280×720、24 SPP、稳机位、0.35 |9.46|3.64|6.46|

12 fps 树冠每帧光流 1.77 px，24 fps 为 0.89。低采样直接关降噪明显更糟；提高内部像素和采样更有效。该段短快门和去摇摆对残差影响小，不能用模糊代替抗走样；锁曝光未改善该段，不能泛化到出树荫瞬间。另以 49–72 帧对照旧片 2–3 秒，左侧重复帧适配 24 fps，右侧逐帧渲染。
