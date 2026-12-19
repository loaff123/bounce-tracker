# How the estimate was checked

The **77.8%** result comes from tracking a simulated ball with a known speed ratio of **78.0%**. Real-video accuracy still needs independent human labels. The recorded clip has no defensible speed estimate.

## From frames to speed

- **Clean simulation.** The [renderer](../analysis/scene.py) produces 81 distinct 960 × 600 images at 60 frames per simulated second. The [detector](../analysis/detect.py) reads the compressed WebP pixels. It segments yellow-green pixels in a fixed crop, closes small holes, ranks contours by area, circularity and displacement, and fits an ellipse. Frames 0, 27, 36 and 68 informed calibration. An initial area agreement threshold of 0.95 rejected the squashed ball at frame 36. Lowering it to 0.94 recovered the centre for display. Contact remains excluded from both fits.
- **Obstruction.** A fixed post covers part of the same scene. Running detection again loses frames 23–48, including contact. The tracker leaves these centres empty and the fit returns no ratio.
- **Recording.** Only the movie was extracted from Loo Kang Wee’s [Tracker Video Analysis: Bouncing Ball](https://www.compadre.org/Portal/items/detail.cfm?ID=11705), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The demo shows WebP copies of frames 0–33. All 70 decoded frames were distinct. Presentation timestamps run from 0 to 2.76 s in 40 ms steps. No slow-motion factor was established. [Background subtraction](../analysis/real.py) uses the median red-minus-green signal from frames 4, 7, 9, 31 and 32. Blur and weak contrast near the floor interrupt the track. Only 8 of 34 frames qualify as reliable, and frame 17 (0.68 s) is a provisional contact location with no detection.

All frame numbers start at 0. Height is ground row minus centre row, positive upward. The simulation uses row 496. The recording uses an approximate floor reference at row 463. A fixed level surface, motion parallel to the image plane and constant image scale allow the scale factor to cancel in a speed ratio. Neither clip establishes calibrated metres and physical time, so we report no speed in m/s or gravity estimate.

The [fit](../analysis/fit.py) requires at least five consecutive reliable points per side, strictly increasing source times and intervals within 5% of the median. Short windows limit the influence of deviations from constant acceleration. With time measured from frame 36 (0.600 s), each side has its own quadratic `h = at² + bt + c`. Its velocity at contact is `b`.

| Flight | Inclusive frames | Velocity (px per source second) | Height RMSE (px) |
| --- | --- | ---: | ---: |
| Descent | 22–35 | −1194.728 | 0.047 |
| Rebound | 37–50 | +929.679 | 0.092 |

[Independent arithmetic](../scripts/audit.py) uses raw centre rows and timestamps to solve the normal equations. The absolute velocity ratio is 0.778151. For equal mass, the fraction of **vertical kinetic energy** retained is its square, about 60.6%. This excludes horizontal motion and spin.

Using 12, 14 or 16 samples per side gives 77.8–77.9% at nominal contact. Evaluating both fitted derivatives one frame earlier or later widens the range across all trials to 73.5–82.4%. The samples stay fixed for each time shift. These are sensitivity checks, with no clipping or statistical confidence claim.

## How well did the detector locate the centre?

[Per-frame errors](../data/errors.json) use Euclidean distance over frames with a raw centre, including flagged detections. Coverage counts missing centres in the denominator. Relative errors divide each distance by its reference radius before aggregation.

| Reference | Detected | Median / max (px) | Median / max (radii) |
| --- | ---: | ---: | ---: |
| [Rendered centres](../data/simulation.csv) | 81/81 (100%) | 0.59 / 0.84 | 0.016 / 0.023 |
| Rendered centres with obstruction | 55/81 (67.9%) | 0.60 / 0.71 | 0.017 / 0.020 |
| [AI visual estimates](../data/visual-estimates.csv), held-out recording frames | 18/23 (78.3%) | 1.39 / 7.79 | 0.232 / 1.417 |

The synthetic comparison includes calibration frames. For the recording, a separate AI agent visually marked enlarged [gridded crops](../data/label-notes.md) without access to tracker output. Of the 23 estimates, 17 show blur. The differences above measure agreement with those estimates. Detection coverage across the entire recorded excerpt was 26/34 (76.5%).

For a human check, work from the [original movie](../assets/source/ball.mp4) without overlays. Fill a copy of the [blank sheet](../data/human-labels.csv) with x, y and horizontal radius in original 720 × 576 pixels. The upper-left pixel centre is (0, 0). Record quality and leave unreadable coordinates blank. Keep the independent estimates and [cached tracking data](../public/tracking.json) unchanged. Run this comparison from the project root with the completed copy named `labels.csv`.

```sh
.venv/bin/python - <<'PY'
import json
from pathlib import Path
from analysis.export import compare, visual_labels
frames = json.loads(Path("public/tracking.json").read_text())["real"]["frames"]
labels = list(visual_labels(Path("labels.csv")))
assert len(labels) >= 12, "Use at least 12 readable frames spanning the bounce"
print(compare(frames, labels)["summary"])
PY
```

## 中文方法与验证

**77.8%** 来自模拟画面的像素跟踪，设定值为 **78.0%**。实拍视频在触地附近跟踪中断，无法可靠估计反弹速度。实拍精度仍待独立人工标注验证。

- **模拟画面**共 81 帧，分辨率为 960 × 600，每模拟秒 60 帧。OpenCV 对压缩后的 WebP 图像做固定区域 HSV 分割，按面积、圆度和位移排序，再拟合椭圆。标定使用第 0、27、36、68 帧。面积匹配阈值 0.95 漏掉了第 36 帧受压变形的球。调至 0.94 后可显示球心，拟合仍排除这一帧。
- **遮挡画面**加入固定立柱，重新检测后第 23–48 帧缺失，覆盖触地时刻。程序保留缺口，不计算速度比。
- **实拍画面**取自上文所列 Loo Kang Wee 的 ComPADRE 作品，采用 CC BY 3.0 许可。只提取视频，前 34 帧转为 WebP。原片共 70 个不同画面，时间戳从 0 到 2.76 秒，间隔 40 毫秒。实际拍摄时间和慢放倍数未获验证。以第 4、7、9、31、32 帧的红绿通道差中位数为背景。近地处有拖影，反差小，34 帧中仅 8 帧可靠。第 17 帧仅为暂定触地点，未检出球心。

帧号从 0 开始。高度等于地面参考行减去球心纵坐标，向上为正。模拟参考行为 496，实拍约为 463。模型假设地面固定且水平，运动平面与成像平面平行，图像比例恒定。缺少距离和物理时间标定，因此不报告米每秒或重力加速度。

时间戳必须递增，间隔与中位数相差不超过 5%。每侧至少需要连续 5 个可靠样本。短时间内近似匀加速，以第 36 帧（0.600 秒）为时间原点，对第 22–35 帧和第 37–50 帧分别拟合二次曲线。独立复算得到触地前后竖直速度为每源视频秒 −1194.728 和 +929.679 像素。速率比为 0.778151。同一质量下，竖直动能保留比例为其平方，约 60.6%，不含水平运动和自转。

每侧取 12、14、16 帧，触地时刻不变时结果为 77.8–77.9%。各组保持样本不变，将求导时刻前后移动一帧，所有试验范围扩大到 73.5–82.4%。结果未经截断，该范围仅反映参数敏感性。

上表统计有球心的帧与参考位置之间的欧氏距离，包括低置信度检测。相对误差先逐帧除以参考半径。覆盖率分母包含漏检帧。模拟统计包含标定帧。实拍对照由另一个 AI 助手在看不到跟踪结果的情况下，目视读取放大网格图。23 个留出帧中有 17 帧模糊。这组误差仅衡量与目测值的一致程度。实拍片段整体检出率为 26/34（76.5%）。

人工复核时，请查看无叠加标记的原视频，在空白表副本中按 720 × 576 原始像素填写横坐标、纵坐标、水平半径和画面质量。左上角像素中心为原点。无法辨认的坐标留空。将副本另存为项目根目录的 `labels.csv`，确保至少 12 帧覆盖下落、触地和反弹，再执行上面的比较命令。
