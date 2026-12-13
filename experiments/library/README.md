# 常州老校区图书馆 · 03 材质与环境校样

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

## 几何依据与限制

`101MEDIA/DJI_0330.JPG` 缩至 1000×750 后顺时针转 20.5°，取左上角 (90,130) 的局部坐标。按屋面分层手工描点，`fit.plan` 将点按假设高度投到局部米制坐标。`build.py` 是基于这些点整理的独立参数化体块，不是自动三角测量；修改控制点后要同步检查体块。南北是近似方向。航高按 120 m、焦距按 24 mm 等效估算，未校正畸变或地面绝对高程。楼层、窗格、门廊和配楼是简化推断，不作为测绘成果。

每个机位由 13 个手选屋顶点求解，另留 2 点检查。当前两机位留出点误差约 3.9–5.3 px（1000 px 宽）；仅检验草图点与影像的一致性，不是完整白模误差。下一轮优先校准真实尺寸、入口与北侧屋顶，补地面参考后再做立面。
