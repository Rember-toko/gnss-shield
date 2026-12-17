# Dark, simple dashboard

## Direction

The trajectory comparison is the main visual. Use black, white and grey for the interface, readable Windows system typography and explicit source labels. Keep colours in the charts so the tracks are easy to distinguish. Avoid decorative cards, gradients, images and technical JSON on the main screen.

Interface tokens: black #000000, surface #141414, text/action white #F5F5F5, muted grey #A0A0A0, grid #252525, borders #3C3C3C. Plot colours stay consistent: white reference, gold GNSS, cyan fusion, violet Shield. Line patterns provide a second cue. Font: Segoe UI/system sans, with tabular numeric metrics. Align labels and charts left; keep the content within 1280px.

## Layout

```text
Collapsible left sidebar         Main results
------------------------         ------------
Workspace                        GNSS Shield
  Simulation                     three relevant metrics
  Recorded replay                trajectory / signal plot
  Signal lab                     error / spectrum plot
Scenario / receiver / source     current decision and reason
More options                     collapsed details
Run scenario                     choose file + download
```

The user's preferred collapsible control is the left sidebar. Navigation and contextual controls belong there; collapsing it gives the data more space. Expandable details remain available as secondary organization. There are three workspaces rather than seven primary tabs, and the main numbers belong only to the selected workspace.

Simulation settings apply through a Run scenario button. A completed run opens with the whole route visible; Play replays it from the beginning. Replay uses one slider and synchronized route/error/integrity state. Plain labels and a short scenario explanation replace technical status codes on the main screen; exact codes and evidence remain in Details. Recorded Shield remains explicitly experimental. Detailed satellite evidence, covariance, provenance and downloads remain behind expandable sections.

Use Streamlit's supported dark theme and minimal toolbar configuration to remove Deploy/developer chrome. Use explicit Plotly dark backgrounds and trace colors rather than relying on browser theme inheritance. No internet font or asset is needed.

## Purpose and readability check

- Sidebar navigation selects which data/experiment the user sees. Scenario, receiver and signal-source controls select actual inputs; seed, method and sensor bias remain under More options.
- Run applies draft settings. Play/Pause, Reset and Full route control the same replay clock as the slider; each changes the user's view of time.
- Error metrics summarize results. Route/error graphs show where and when methods differ. Current decisions include a plain-language reason derived from actual detector evidence.
- Technical details explain decisions and provenance. The duplicated full research-results table is replaced by source/run information; the complete report remains downloadable.
- Downloads use one file selector and one action button rather than a row of competing buttons. Position CSV includes coordinates and error, not only the decision log.
- Primary contrast styling covers both normal buttons and form-submit variants, including nested labels and disabled states. Disabled controls remain disabled; opacity is not used to make their text unreadable.

## Review boundary

Evidence revision: replay includes measured checks and thresholds, evaluator-only shaded injected-fault intervals, response/false-alarm summary, and a modeled uncertainty ellipse. Service-unusable selected estimates are dotted and lose their current-position marker; raw error curves remain complete. Recorded decision inspection labels unsupported evidence unavailable. Legacy policy is retained only in research outputs, keeping everyday controls small.

The design is based on the existing source and user preference. No connected browser was available for screenshot inspection. Verify navigation, settings, replay and recorded receiver changes with AppTest; do not claim screenshot/visual QA was performed.
