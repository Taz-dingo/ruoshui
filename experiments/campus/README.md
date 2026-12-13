# 若水路 · 东段树荫校样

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

`square.blend` 是单独的校样，不改动前一阶段的视频工程。`0795.png` 对照 `plates/101_0795.jpg`，`lawn.png` 检查正面台阶。相机背景依赖本地 plates，周边建筑、草坪退化痕迹和旗台小构件仍不完整。
