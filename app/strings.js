const copy = {
  name: ['Ball tracking', '球体追踪'],
  source: ['Source', '源代码'],
  question: ['How fast does the ball bounce back?', '球反弹时的速度有多快？'],
  show: ['Show the bounce', '查看反弹'],
  full: ['Full trajectory', '完整轨迹'],
  before: ['Before the gap', '查看中断前一帧'],
  inspect: ['Jump to gap', '跳至追踪中断处'],
  motion: ['Motion view', '运动画面'],
  overlay: ['Overlay', '显示轨迹'],
  chart: ['Height over time', '高度变化'],
  descent: ['Descent', '下降'],
  rebound: ['Rebound', '反弹'],
  frame: ['Frame', '帧'],
  sim: ['Simulated', '模拟画面'],
  footage: ['Recorded', '实拍画面'],
  impact: ['Impact', '触地'],
  lost: ['Tracking lost', '追踪中断'],
  height: ['Height (px)', '高度 (px)'],
  time: ['Time (s)', '时间 (s)'],
  noData: ['No observation', '未检测到球'],
  uncertain: ['Unreliable centre', '球心位置不可靠'],
  play: ['Play', '播放'],
  pause: ['Pause', '暂停'],
  prev: ['Previous frame', '上一帧'],
  next: ['Next frame', '下一帧'],
  reset: ['Reset', '重置'],
  scrubber: ['Scrub frames', '逐帧拖动'],
  speed: ['Playback speed', '播放速度'],
  examples: ['Try another clip', '切换片段'],
  step: ['Step frame', '逐帧'],
  space: ['Space', '空格'],
  toggle: ['Play / pause', '播放 / 暂停'],
  clean: ['Clean bounce', '清晰反弹'],
  cleanNote: ['Simulated · 60 fps', '模拟 · 60 帧/秒'],
  gap: ['Lost tracking', '追踪中断'],
  gapNote: ['Simulated · Occlusion', '模拟 · 遮挡'],
  real: ['Real footage', '实拍片段'],
  realNote: ['ComPADRE · 25 fps', 'ComPADRE · 25 帧/秒'],
  method: ['How it works', '分析方法'],
  download: ['Download tracking data', '下载追踪数据'],
  credits: ['Credits & licenses', '来源与许可'],
  retained: ['of vertical speed retained', '的竖直速度得以保留'],
  gapFail: [
    'No estimate. The post hides the ball at impact, leaving a gap between the two flights.',
    '无法估算。立柱遮挡了触地时的球，两段飞行之间缺少观测数据。',
  ],
  realFail: [
    'No estimate. Motion blur hides contact and leaves too few reliable points near the bounce.',
    '无法估算。运动模糊导致触地点丢失，反弹附近的可靠观测点不足。',
  ],
};
export const translate = (zh) => (key) => copy[key][Number(zh)];

export function method(d, zh) {
  const c = d.comparison;
  const pct = (r) => (r * 100).toFixed(1) + '%';
  const fit = d.fit;
  const raw = zh
    ? `共 ${d.frames.length} 帧，检测到 ${d.detected} 个球心，其中 ${d.reliable} 帧满足自由飞行筛选条件。高度等于地面坐标 ${d.ground_y} 减去球心的 y 坐标，单位为像素。`
    : `OpenCV found ${d.detected} centres in ${d.frames.length} frames. ${d.reliable} passed the free-flight checks. Height is the ground line at ${d.ground_y} px minus the centre’s vertical pixel coordinate.`;
  const intro = zh
    ? '页面使用预先计算的追踪数据，播放与曲线共享原始时间戳。假设相机和地面固定、运动近似在同一平面内且成像比例不变。未标定实际距离与物理时间，因此不报告米每秒或重力加速度。'
    : 'Playback and the chart use source timestamps and cached OpenCV measurements. We assume a fixed camera, a level stationary surface and motion in one plane at constant scale. Without calibrated distance and physical time, we omit SI speeds and gravity.';
  const comparison = zh
    ? `与${d.simulated ? '模拟真值' : '独立的 AI 目测参考'}对比，检出 ${c.detected}/${c.total} 帧。球心误差中位数为 ${c.median_px.toFixed(2)} px，最大值为 ${c.max_px.toFixed(2)} px。真人标注验证尚未完成。`
    : `Against ${d.simulated ? 'simulated ground truth' : 'independent AI visual estimates'}, coverage was ${c.detected}/${c.total}. Median centre error was ${c.median_px.toFixed(2)} px and the largest was ${c.max_px.toFixed(2)} px among detections. Human validation is outstanding.`;
  let detail;
  if (fit.ok) {
    const rows = [fit.window - 2, fit.window, fit.window + 2]
      .map((n) => {
        const cells = fit.sensitivity
          .filter((v) => v.window === n)
          .map((v) => '<td>' + (v.ratio === null ? '—' : pct(v.ratio)) + '</td>')
          .join('');
        return '<tr><th scope="row">' + n + '</th>' + cells + '</tr>';
      })
      .join('');
    const energy = pct(fit.ratio ** 2);
    detail = zh
      ? `<h3>反弹速度对取样窗口的敏感性</h3><p>在触地帧 ${fit.contact} 前后各选 ${fit.window} 个连续可靠点，分别拟合二次曲线。短窗口可减小阻力的影响。排除触地帧，计算两侧导数绝对值之比。竖直动能保留比例等于速率比的平方，即 ${energy}。</p><p>表中改变每侧样本数，并将求导时刻前后移动一帧。模拟设定为 78.0%。</p>`
      : `<h3>How sensitive is the estimate?</h3><p>We fit a quadratic to ${fit.window} consecutive points on each side of impact, excluding frame ${fit.contact}. Short windows limit the effect of drag. The ratio of the absolute slopes gives speed retention. Vertical kinetic energy retention is its square, ${energy}.</p><p>Vary the samples per side and evaluate one frame early or late. The simulation sets speed retention to 78.0%.</p>`;
    detail += `<table><thead><tr>${(zh ? ['每侧帧数', '提前一帧', '触地', '延后一帧'] : ['Frames per side', '−1 frame', 'Impact', '+1 frame']).map((s) => '<th>' + s + '</th>').join('')}</tr></thead><tbody>${rows}</tbody></table>`;
  } else {
    detail = zh
      ? '<h3>为什么没有速度比？</h3><p>必须能识别触地点，且两侧各有至少五个连续可靠的自由飞行样本。追踪中断处不插值。空心点表示不可靠的检测，不能用于拟合。</p>'
      : '<h3>Why is there no speed ratio?</h3><p>We need an identifiable impact and at least five consecutive reliable free-flight samples on each side. We leave gaps open. Hollow points mark uncertain detections excluded from the fit.</p>';
    if (!d.simulated)
      detail += `<p>${zh ? '实拍视频来自' : 'Footage by'} Loo Kang Wee, <a href="https://www.compadre.org/Portal/items/detail.cfm?ID=11705" target="_blank" rel="noopener">Tracker Video Analysis: Bouncing Ball</a>, <a href="https://creativecommons.org/licenses/by/3.0/">CC BY 3.0</a>. ${zh ? '节选、转码、裁切并添加轨迹。第 17 帧为推测触地时刻。' : 'Excerpt converted to WebP, cropped and overlaid. Frame 17 is a provisional impact time.'}</p>`;
  }
  return `<div><h3>${zh ? '从画面到高度' : 'From pixels to height'}</h3><p>${raw}</p><p>${intro}</p><p>${comparison}</p></div><div>${detail}</div>`;
}
