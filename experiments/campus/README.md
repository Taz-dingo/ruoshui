# 若水路 · 东段树荫校样

仓库根目录执行 `blender -b --factory-startup --python-exit-code 1 -P experiments/campus/avenue.py`（Blender 5.2）。输出 `outputs/campus/avenue/avenue.blend`、步行首尾帧及路牌侧视图。主相机高 1.62 m，向西走约 17 m，24 fps、288 帧，仅渲染静帧。路牌字形使用本机宋体，没有该字体时保留空牌。

- 若需重做底图，先完成 `experiments/library/README.md` 中的 sfm50，再用 `outputs/library/env/bin/python experiments/campus/map_flight.py "/Volumes/'w'"`。2025 年 7 月垂直航拍按平地近似拼接，2 px/m，坐标约沿图书馆测量轴；非正射测绘，尤其树冠和屋顶会有视差。
- 本地 2023 年 4 月东门段视频：P1032061 看双排行道树的分枝和白涂层，P1033141 看若水路牌与蓝底立杆，P1033697 看逆光树冠与远处开口，P1033704 看路缘和绿化。仅作视觉参考，工程不引用或分发视频。
- 用夏季树冠覆盖和春季地面视线做独立观感试验。路宽约 12 m、株距约 8 m、树形及路牌位置均为估算；红色挂旗是参考色块，不保证 2025 年仍挂着。尚未还原东门门体、若水广场、两侧建筑和完整通行路线。
