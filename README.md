# Ball tracking

[Open the interactive demo](https://loaff123.github.io/bounce-tracker/) · [Mobile view](docs/mobile-result.png) · [Measurements and validation](docs/method.md) · [简体中文](#简体中文)

**How fast does the ball bounce back?** In the simulated clip, OpenCV measures **77.8%** of the incoming vertical speed. The renderer was set to 78.0%. The real recording loses the ball at contact, so the app withholds a result for that clip.

![Ball tracking paused at first contact beside the synchronised height chart](docs/desktop.png)

## Try it

1. Choose **Show the bounce** to zoom into the two fitted flights. Step with **←** and **→** or drag across the chart. Space plays and pauses when the page has focus.
2. Turn off **Overlay** to see the source pixels. Change playback speed, switch to 中文 or return to the full trajectory. Reset restores the first clip at impact and keeps your language.
3. Choose **Lost tracking** to see a post obscure the ball in frames 23–48. Choose **Real footage** for a second failure caused by blur and the low contrast between the ball and the baseboard. Use **Before the gap** and **Jump to gap** to compare the last detection to the missing impact.
4. Expand **How it works** for assumptions and sensitivity, or download the [cached measurements](public/tracking.json). The browser needs only the static files.

[Desktop result](docs/desktop-result.png) · [Mobile first frame](docs/mobile.png)

## Where the number comes from

The synthetic sequence uses a stationary camera and a level court. The detector works on decoded WebP pixels without reading the [renderer’s reference centres](data/simulation.csv). It ranks HSV contours by size, circularity and plausible displacement. Height is measured upward from the floor in pixels. No physical distance calibration or physical clock is assumed.

At **0.600 s**, frame 36 shows deformation. Excluding that frame, the fitted vertical velocities are −1194.728 and +929.679 px per source second. Their absolute ratio gives **77.8% speed retention**, equivalent to **60.6% vertical kinetic energy retention** for the same mass. Changing the window and shifting the evaluation time by one frame gives **73.5–82.4%**. This range measures sensitivity.

| Example | Raw centres | Eligible for free flight | Speed estimate |
| --- | ---: | ---: | --- |
| Simulated bounce | 81/81 | 80 | 77.8% |
| Same bounce with a post | 55/81 | 55 | Withheld |
| ComPADRE excerpt | 26/34 | 8 | Withheld |

For the clear simulation the median centre error was 0.59 px (0.016 radii) and the maximum was 0.84 px (0.023 radii). An independent AI visual inspection of 23 held-out frames from the recording yielded 18 comparable detections with a median difference of 1.39 px and maximum of 7.79 px. **Real tracking accuracy remains unverified by people.** The [blank annotation sheet](data/human-labels.csv) and [comparison procedure](docs/method.md) support a human check.

## Reproduce locally

Tested with Python 3.12, FFprobe 7.1.5 from FFmpeg, Node 24 and pnpm 11.25.0. The checked-in frames and measurement export are sufficient for the site build. From the project root run the following to regenerate them and test the science.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m analysis.export
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/audit.py
```

The last command recomputes the two slopes from raw timestamps and y coordinates with the Python standard library. It also checks the two refusals.

```sh
pnpm install --frozen-lockfile
pnpm build
pnpm exec playwright install chromium
pnpm test
pnpm preview
```

Visit [the local demo](http://127.0.0.1:4173/bounce-tracker/). If Chromium is already installed, skip the browser download and run `CHROMIUM_PATH=/usr/bin/chromium pnpm test`. The tests start their own server as needed. To refresh screenshots, run `SAVE_SHOTS=docs pnpm test`. Local runs omit the two public link checks.

The build bundles the JavaScript, cached tracking data, font and local images with relative URLs. Only the contents of `dist/` belong on the `gh-pages` branch, with `index.html` and `.nojekyll` at its root. The following command runs the complete browser suite against a deployed site.

```sh
DEMO_URL=https://loaff123.github.io/bounce-tracker/ pnpm test
```

## Checks and known limits

The 20 Python tests include empty frames, occlusion, insufficient samples, bad timestamps, constant slow motion and known speed ratios. One counterexample passes straight through the expected contact point without reversing direction. Dividing absolute speeds alone would report 100%. The fitter rejects it. Another fixture with a 120% rebound checks that the estimator never clips the result.

The signed-out Playwright checks use Chromium at 1440 × 900 and an emulated mobile viewport at 390 × 844. They cover frame alignment through impact and resizing, playback, language state, reset, the two failures, all 116 image assets and both directions of the repository link. A first public run counted requests before the recording finished loading. The test now waits for every expected image. The static output was also reproduced byte for byte in a clean project directory.

## Provenance and reuse

- Loo Kang Wee, [Tracker Video Analysis: Bouncing Ball](https://www.compadre.org/Portal/items/detail.cfm?ID=11705) (2012), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Only the MP4 was extracted from the [TRZ archive](https://www.compadre.org/osp/document/ServeFile.cfm?ID=11705&DocID=2583&TrackerSet=1). The [source movie](assets/source/ball.mp4) retains all 70 distinct frames. The demo converts the first 34 to WebP, crops for display and adds optional tracking graphics. Credit the author and indicate modifications when reusing this material. The project has no implied endorsement.
- The recording has uniform 40 ms presentation intervals. The physical capture rate and any slow-motion factor are unconfirmed. Interlacing and motion blur prevented a defensible flight fit. We therefore rendered the working example and a separate occlusion test. [OpenCV’s range threshold tutorial](https://docs.opencv.org/4.x/da/d97/tutorial_threshold_inRange.html) describes the segmentation operation.
- Inter is distributed under the SIL Open Font License 1.1. Lucide uses ISC and MIT terms. The build includes both license files. New code, documentation and simulated content are original to this project. No additional redistribution license is granted for those materials.
- The [method notes](docs/method.md) record the contact threshold failure, calibration, error definitions, window selection and the limits of the visual references. An early clip-switching bug was corrected by separating chart timestamps from translation keys.

## 简体中文

[打开交互演示](https://loaff123.github.io/bounce-tracker/) · [手机截图](docs/mobile-result.png) · [方法与误差](docs/method.md#中文方法与验证)

**球反弹时的速度有多快？** 模拟画面中，OpenCV 根据球心位置估算出反弹竖直速率为入射竖直速率的 **77.8%**，模拟设定值为 78.0%。同一质量下，竖直动能保留约 **60.6%**。改变拟合窗口并将触地时刻前后移动一帧，结果范围为 73.5–82.4%。

- 点击“查看反弹”放大触地前后的两段拟合曲线。可用方向键逐帧查看，也可拖动进度条或图表。关闭轨迹即可检查原始画面。切换语言保留当前状态，重置时保留语言。
- “追踪中断”展示立柱遮挡球的情况。“实拍片段”中球在近地时模糊，触地帧未检出。两种情况均保留缺口，不输出速度比。点击“查看中断前一帧”可对比中断前后画面。
- 实拍素材来自 Loo Kang Wee 的 ComPADRE 项目，按 CC BY 3.0 使用。仅提取视频，将前 34 帧转为 WebP，显示时裁切并叠加轨迹。复用时请署名并说明改动。新编写的代码、文档与模拟画面未额外授予再分发许可。
- 23 个留出帧的独立 AI 目测结果仅供比较。实拍精度仍需人工复核，可使用[空白标注表](data/human-labels.csv)。没有距离与物理时间标定，因此不报告米每秒或重力加速度。
- 使用上面的命令重建数据、独立复算速度并运行测试。静态页面只需要 pnpm 构建，部署目录为 `dist/`。测试覆盖 1440 × 900 和 390 × 844 两种视口。
