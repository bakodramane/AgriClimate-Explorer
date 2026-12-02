import { useEffect, useRef } from 'react';
import * as echarts from 'echarts/core';
import { LineChart, ScatterChart } from 'echarts/charts';
import { GridComponent, LegendComponent, TooltipComponent, MarkLineComponent } from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers';
import type { EChartsCoreOption } from 'echarts/core';

echarts.use([LineChart, ScatterChart, GridComponent, LegendComponent, TooltipComponent, MarkLineComponent, CanvasRenderer]);

interface Props {
  option: EChartsCoreOption;
  height: number;
  ariaLabel: string;
  testId?: string;
}

export function EChart({ option, height, ariaLabel, testId }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const chart = useRef<echarts.ECharts | null>(null);
  useEffect(() => {
    if (!ref.current) return;
    chart.current = echarts.init(ref.current, undefined, { renderer: 'canvas' });
    const ro = new ResizeObserver(() => chart.current?.resize());
    ro.observe(ref.current);
    return () => {
      ro.disconnect();
      chart.current?.dispose();
      chart.current = null;
    };
  }, []);
  useEffect(() => {
    chart.current?.setOption(option, true);
  }, [option]);
  return <div ref={ref} role="img" aria-label={ariaLabel} style={{ height, width: '100%' }} data-testid={testId} />;
}

/** Shared chart chrome, from CSS custom properties so light/dark themes stay in sync. */
export function chartInk() {
  const cs = getComputedStyle(document.documentElement);
  const v = (n: string, d: string) => cs.getPropertyValue(n).trim() || d;
  return {
    text: v('--text-primary', '#191919'),
    muted: v('--text-secondary', '#666666'),
    grid: v('--grid', '#e7e7e7'),
    axis: v('--axis', '#c2c2c2'),
    surface: v('--surface-1', '#ffffff'),
    s1: v('--series-1', '#257de0'),
    s2: v('--series-2', '#f47230'),
    s3: v('--series-3', '#00b894'),
  };
}
