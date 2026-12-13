# 常州老校区图书馆 · 05 地面入口校样

按顺序生成 03、完成五向联合测量，再生成独立的 `sfm50/v04/`。同一测量批次的相机、点云与照片不可混用。

## 03 材质与环境校样

目标为素材最完整的 2025 年老校区航拍快照。按原片机内时间，7 月 5 日 680 张、7 月 6 日 959 张；不据此断定相机时钟绝对准确。历史照片只辅助辨认，不用于复原其他年代。

本轮以 `101MEDIA/DJI_0330.JPG`、`101MEDIA/DJI_0834.JPG` 的树冠分布、屋顶色块和硬地范围为参照。`landscape.py` 生成世界坐标材质与固定随机种子的四种共享树网格。树位、屋顶管线、铺装分缝和日照均为视觉近似，不是逐项实测。直接运行 build.py 即包含这些细节。

立面按 `101MEDIA/DJI_0834.JPG` 调整南侧八开间、斜向入口、屋顶基座和题字，按 `102MEDIA/DJI_0007.JPG` 调整塔楼东面开窗及中庭格栅。图书馆三字用本机宋体近似，缺少 macOS Songti.ttc 时省略，未复刻原书法。

独立 Blender 5.2 研究工程。所有命令在仓库根目录运行；不依赖网页、SOG、网络资产或原片即可重建白模。`outputs/library/` 为本地输出，不提交原片、逐张定位表、渲染和工程二进制。

```sh
uv venv outputs/library/env --python 3.11
py=outputs/library/env/bin/python
uv pip install --python "$py" numpy==2.4.6 pillow==13.0.0 opencv-python-headless==5.1.0.95
"$py" experiments/library/fit.py
blender -b --factory-startup --python-exit-code 1 -P experiments/library/build.py
```

打开 `outputs/library/library.blend` 查看可编辑对象。`entry.png` 是自选入口视角，`forecourt.png` 为离地约 2 m 的近景检查；`south.png`、`north.png` 为拟合机位。Cycles 低采样仅用于校样。

有原盘时另可运行（卷名包含单引号）：

```sh
root="/Volumes/'w'"
"$py" experiments/library/survey.py "$root"
"$py" experiments/library/compare.py "$root"
```

- `photos.csv` 读取两目录全部 JPG 的头信息，未逐张解码验损。1639 张 FC3170、4000×3000；1638 张通过附近经纬度粗筛，`101MEDIA/DJI_0037.JPG` 为零坐标。云台俯仰来自 DJI 私有字段，按十分之一度解读，取整后 -90° 579 张、-60° 1052 张，其余 8 张。
- `Capture Model/SchoolModel` 的图书馆属于新校区，不做对齐，不进入建模。仅在 `survey.py` 后显式加 `--inspect-new-campus` 时检查两组独立 OBJ 并输出 `library.png`、`west_playground.png` 顶点高度图。
- `comparison.jpg` 左侧原片、右侧同裁切渲染。南面 `101MEDIA/DJI_0834.JPG`，北面 `102MEDIA/DJI_0279.JPG`。参考同盘 `常州校区老照片` 的 1995 年施工照、2001 年全景辨认主楼。

## 五向联合测量（独立于 03，不会覆盖手工工程）

先按上文生成 `photos.csv`。使用 COLMAP 4.0.1 CPU 和一个未使用的输出目录：

```sh
run=outputs/library/sfm50
"$py" experiments/library/select_views.py "$root" "$run"
bash experiments/library/reconstruct.sh "$run"
"$py" experiments/library/check_sfm.py "$run"
blender -b --factory-startup --python-exit-code 1 -P experiments/library/inspect_sfm.py -- "$run"
```

1. 按云台朝向（不是飞机所在方位）分组，用针孔投影估算屋顶四角视野占比；不判断遮挡。每组取 10 张，保留原四张参考，降低高空远景权重。`views.csv` 为候选排名，`views.jpg` 为联系表，部分相片只覆盖局部。两目录同编号不是同一张。
2. 1280×960 共享 SIMPLE_RADIAL 内参，穷举匹配后增量建图。首轮 30 张，扩容后 50 张全部注册、21347 点、平均重投影误差 0.58 px（重跑可能浮动）。此误差不是建筑测量精度。只保留至少三次观测、误差低于 1.2 px 的点到 `local.xyz`。
3. GPS 高度跨航次不一致。以名义 114 m 等高航线估计竖直轴，用 GPS 水平基线拟合尺度（本次平面残差中位 1.24 m），用前场道路点中位数作零高。局部原点为 0330 相机垂足，横轴随屋面草图，不等于 03 的绝对坐标。`survey.blend` 以编辑模式展示稀疏点和相机，背景图依赖旁边的 `plates/`；不是稠密表面模型。
4. `roofs.csv` 比较局部屋面点高度分布与 03 体块顶高，两者有女儿墙等口径差异。50 张解南楼、北楼、东北翼、东翼、塔楼中位分别约 18.3、25.5、18.4、11.2、29.5 m；与有重叠的 30 张解差均小于 0.2 m，不代表绝对精度。`corners.csv` 用三张既有手选像点重新三角化，最大误差超过 5 px 的角点标为不采用。未实测控制长度，不把屋面高度当作女儿墙高度。

## 04 从测量坐标生成建筑与对照

```sh
blender -b outputs/library/library.blend --python-exit-code 1 -P experiments/library/calibrate.py -- "$run"
blender -b "$run/v04/library.blend" --python-exit-code 1 -P experiments/library/verify.py
"$py" experiments/library/proof.py "$run"
```

- `v04/library.blend` 独立保留。按 `101_0330` 在各屋面高度上的投影手工描出分翼平面，按 `roofs.csv` 中位数调整五块屋面板上表面，非外墙顶。南墙参考 `101_0833` 的平面校正视图，重排八开间及中间错层；底层遮挡、门廊、天窗和周边配楼仍为估算。平面参数针对本次坐标系，换航次需重新描点。
- `v04/comparison.jpg` 每行从左到右为去畸变原图、模型屋面投影、同机位 Cycles 校样。五行依次为垂直、由南向北、由北向南、由东向西、由西向东。另有 `entry.png` 和 `forecourt.png`。
- `v04/overlay/` 给每个已注册相机输出屋面轮廓，青色为楼翼与核心屋面，黄色为入口屋面与天窗。不剔除遮挡，不是建筑外轮廓。`verify.py` 核对保存后的五处高度与相机投影实现，不能证明建筑与实物间误差。

## 05 从通行路线检查门廊

```sh
blender -b "$run/v04/library.blend" --python-exit-code 1 -P experiments/library/portico.py
```

- 时间基准仍是 2025 航拍。`101MEDIA/DJI_0832.JPG`、`DJI_0834.JPG` 可见左侧四扇窗、深色面板、斜向挑檐、题字与折角台阶；[卢利栋《那些留在记忆的河海大学常州老校区》](https://www.imlld.com/2023/hhuc-old-campus)（2023-08-31，末图，CC BY-NC-SA 4.0）补充檐下玻璃门位置与左侧扶手。仅作观察参考，原图不嵌入工程。门分格、坡度、面砖、字形和步行轨迹为推断；不移植当年的展板和亮灯状态。
- 打开 `v05/library.blend`，播放 `Approach`（1–288 帧，24 fps）。四张 `walk-*.png` 检查侧向遮挡、窗和门的相对位置、题字下的凹进、近看门框。`forecourt.png` 和 `101_0832.png` 复核整楼与航拍；仅采样渲染，不是完整影片。右侧题刻原文、绿化及台阶尺寸仍需补证。

## 几何依据与限制

`101MEDIA/DJI_0330.JPG` 缩至 1000×750 后顺时针转 20.5°，取左上角 (90,130) 的局部坐标。按屋面分层手工描点，`fit.plan` 将点按假设高度投到局部米制坐标。`build.py` 是基于这些点整理的独立参数化体块，不是自动三角测量；修改控制点后要同步检查体块。南北是近似方向。航高按 120 m、焦距按 24 mm 等效估算，未校正畸变或地面绝对高程。楼层、窗格、门廊和配楼是简化推断，不作为测绘成果。

每个机位由 13 个手选屋顶点求解，另留 2 点检查。当前两机位留出点误差约 3.9–5.3 px（1000 px 宽）；仅检验草图点与影像的一致性，不是完整白模误差。下一轮优先校准真实尺寸、入口与北侧屋顶，补地面参考后再做立面。
