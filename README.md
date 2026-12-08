# ROBOMINI 第 1 项 · 灯效识别与标注

[观看离线演示](results/q1_offline_demo.mp4) · [待激活标注图](results/on4_01.png) · [已激活标注图](results/on2_01.png)

![待激活识别示例](results/on4_01.png)

输入是 12 张 USB 摄像头翻拍手机屏幕的 1280×720 原图。按预先手工选定的范围裁出盘面，程序用蓝色通道差值找亮灯、清除小斑点，并按灯条数量和相对位置分类，再把结果标回原图。

| 状态 | 结果 |
| --- | --- |
| 待激活，四条亮 | 3/3 |
| 已激活，两条相对亮 | 4/4 |
| 未选中，无灯亮 | 5/5 |

识别结果和人工核对一致的 12 张均为受控翻拍，使用了手工裁剪框。真实机关、整场景自动定位及连续视频尚未验证。

## 复现

在仓库根目录安装 `requirements.txt` 中的依赖，使用 Python 3.13 运行。

```text
python -m pip install -r requirements.txt
python annotate_photos.py --output-dir reproduced --video
```

`samples/` 存原图，`samples.json` 记录手工裁剪框和人工核对的状态，`results/` 存程序输出。
