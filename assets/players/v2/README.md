# 경기 시점에 맞춘 선수 시트 v2

- `batter_sheet.png`: 128×128 셀 8개. 포수 뒤에서 보이는 우타자 뒷모습/옆모습.
- `pitcher_sheet.png`: 같은 규격의 정면 투수 8프레임.
- `source_grid.png`: 내장 image_gen으로 생성·수정한 원본 4×4 시트.
- `registration.json`: 잘라낸 크기와 발 기준점. 셀 하단에서 18px를 발 기준으로 사용.

타자는 과한 레그킥을 없앤 짧은 앞발 스텝으로 수정했습니다. 투타 화면에서만 이 시트를 사용하고, 구장 전체 화면의 작은 수비·주루 캐릭터는 별도로 유지합니다.

수업의 `clip_draw` 방식으로 프레임을 자르며, 경과 시간으로 한 번 재생한 뒤 준비 자세로 돌아갑니다. 투수의 릴리스는 와인드업 시작 0.68초, 타자의 접촉 프레임은 입력 0.10초 뒤입니다. 프레임별 시간은 `player_sprites.py`에 있습니다. 그림을 교체할 경우 릴리스 위치와 배트 접촉 위치를 게임 화면에서 다시 확인해야 합니다.

## 제작 도구와 프롬프트

내장 image_gen으로 시점을 새로 생성하고, 뒷다리를 드는 오류를 수정했습니다. Pillow는 요청된 시트 자르기, 동일 배율 정리, 발 위치 등록과 GIF 미리보기에 사용했습니다.

3번째 프레임 추가 수정: 앞발을 디딜 때 어깨가 먼저 돌아가지 않도록 손과 배트를 뒤에 유지했습니다. 내장 image_gen 결과에서 해당 셀만 잘라 교체하여 나머지 7개 타자 프레임과 투수 시트는 그대로 유지했습니다. 수정한 셀 원본은 `batter_frame3_source.png`입니다.

추가 수정 프롬프트: Correct ONLY the third batter pose (top row, third column). This is the load-to-stride transition BEFORE the swing, not a follow-through. Keep the batter's chest and shoulders closed like the second pose, both hands together near the rear shoulder, bat angled upward behind the helmet. Front foot has just planted slightly forward to screen-right; rear foot stays grounded, rear knee bent, no lifted leg. Do not rotate the back fully towards the camera yet. Preserve exact character, pixel art treatment, sprite size, camera angle, foot baseline and transparent background. Keep all other poses unchanged.

이전 수정 프롬프트:

Correct this production baseball sprite atlas, preserving exact 4x4 cell layout and all pitcher frames in bottom two rows unchanged. Keep the rear-view batter, cream/red uniform, scale, crisp pixel-art style and transparent background. CRITICAL fix the BATTER footwork and swing in TOP TWO ROWS. The existing second cell incorrectly raises the rear leg; REMOVE that knee-lift entirely. Use a compact NO-LEG-KICK baseball swing instead. Both feet remain close to the ground in all eight batter frames. Batter is right handed facing upper-right pitcher, viewed from rear three-quarter left. The foot closer to the upper-right pitcher is the FRONT foot; rear foot stays back at lower-left. Frame 1 stance bent knees both feet grounded. Frame 2 load weight onto rear leg, FRONT heel just barely lifts, NO raised knee, NO lifted rear leg. Frame 3 FRONT foot slides a short step TOWARD the upper-right pitcher and plants. Frame 4 hips rotate around the planted FRONT leg and the REAR heel starts rotating, rear toe remains touching ground. Frame 5 CONTACT: bat sweeps through the strike zone toward screen RIGHT, arms extended, both hands on ONE bat, front leg braced, rear heel up with rear toe still on ground. Frame 6 bat follows across body, rear foot pivots only, no kick. Frame 7 high follow-through around opposite shoulder with both feet stable. Frame 8 ready again. The bat must go from behind shoulder across a LOW horizontal-ish contact plane in front of torso, not stay diagonally overhead in contact frames. No jumping or one-leg balancing. Preserve regular equal-sized cells, identical anatomical scale, foot-baseline alignment and generous margins. All sprites fully fit in their own cell. No labels, scenery, shadows, smoke, glow, halos or stray pixels. True transparent background. Do not change the pitcher's front-facing direction, clothing, handedness or animation poses.
