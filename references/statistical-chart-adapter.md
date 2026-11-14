# Statistical Chart Adapter

## Scope

Use `statistical-chart` for static charts made from real tabular or model data: box/violin/bar/line/scatter plots, ROC and calibration curves, PCA, correlation matrices, survival/forest plots, and multi-panel figures. Use `interactive-widget` when the requested deliverable is a browser interaction or dashboard. A Sankey chart is a two-column flow visualization, not a process map.

`pro-chart` is a separate provider, not part of the lvsea-draw repository. It exposes 23 chart types through `plot()` and `plot_combo()`. Discover its Skill entry and Python environment at execution time. A configured route does not prove that the provider or its dependencies are available. Do not copy the provider source into this repository or install dependencies silently; its supplied package does not include a license file.

## Data And Statistics

- Use the user's file, table, or arrays as the numeric source. Preserve the input and record the selected columns, units, groups, and any filtering. Do not fabricate values to fill a chart.
- Before adding a significance annotation, confirm the study design, comparison groups, test, assumptions, and any multiple-comparison correction. The provider's current `plot()` API does not expose a `test_type` override; `plot_bar()` and `plot_box()` call its automatic test selector when `sig_pairs` is used. Do not treat that default as validated research output.
- The provider's automatic normality selector uses `kstest(sample, 'norm')` for groups over 5,000 observations, comparing raw measurements with a fixed standard-normal distribution. Do not rely on that branch to select a publication test. If the method cannot be validated independently, omit significance annotations and report the limitation.
- Do not promise `chart_script_{timestamp}.py`: the supplied implementation does not generate it. Save an invocation script only when one is actually created for the task.

## Output And Verification

Pass an explicit user-selected `output_dir`; the provider defaults to `./output`, which could otherwise write into the current project. PNG is the default, while PDF and SVG are available when requested. The provider may return an Excel workbook or Markdown report only for chart functions that return statistics; verify the returned paths instead of promising these files for every chart.

Prefer the requested publication aspect ratio and dimensions over lvsea-draw's general 16:9 presentation default. The provider's single-figure default is 7 x 5.5 inches; choose dimensions explicitly for multi-panel figures or a different target.

Check the input-to-axis mapping, file existence and non-zero size, requested format/resolution, CJK rendering, label/legend fit, and the rendered image itself. If a canonical SVG is emitted, run lvsea-draw's editable PPTX companion flow and report its independent quality and conversion status; do not assume that every Matplotlib SVG converts cleanly.

If the provider or required Python packages are missing, report `missing_capabilities`. A static chart request may use another locally available plotting library only after probing it; never silently switch to an interactive dashboard or claim a pro-chart render that did not occur.
