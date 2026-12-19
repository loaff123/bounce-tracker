# Independent visual estimates

An AI assistant read the ball positions by eye from the original ComPADRE ball.mp4 frames. These are approximate reference labels. They do not establish human ground truth. No other annotations, tracking outputs, segmentation, trajectory fitting or automatic ball detection were used.

- FFmpeg decoded the selected original 720 × 576 frames to PNG. The first video frame is 0. The origin is the centre of the top-left pixel, with x increasing to the right and y downward. All distances are in source pixels.
- The inspection sheets paired unfiltered 10× nearest-neighbour crops with copies showing a 5-pixel grid. The centre was estimated from the visible outline or midpoint of the main streak, ignoring the shadow and faint ghost images where possible.
- Radius estimates use the horizontal half-width. The clearer frames, especially 26–29, indicate a typical radius of about 6 px. Vertical streak length is unreliable as a size measure. Half-pixel entries indicate visual estimates between grid marks and imply no accuracy guarantee.
- “clear” means the outline was sufficiently compact to identify the centre. “blur” indicates appreciable smearing, so the vertical coordinate is less reliable. All 23 frames had a discernible ball or streak. The red-brown baseboard makes frames 16–18 particularly uncertain. Frame 17 shows the ball near the floor during the exposure, without resolving the exact moment of contact.
