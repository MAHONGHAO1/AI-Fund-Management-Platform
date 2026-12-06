import { describe, expect, it } from 'vitest';
import { normalizedHistorySeries } from './history';

describe('normalizedHistorySeries', () => {
  it('rebases both series to 100 and aligns them by date', () => {
    const result = normalizedHistorySeries(
      [{ date: '2026-01-01', nav: 1.5 }, { date: '2026-01-02', nav: 1.8 }],
      [{ date: '2026-01-01', nav: 4500 }, { date: '2026-01-03', nav: 4950 }],
    );

    expect(result.dates).toEqual(['2026-01-01', '2026-01-02', '2026-01-03']);
    expect(result.nav).toEqual([100, 120, null]);
    expect(result.benchmark).toEqual([100, null, 110]);
  });

  it('anchors both series to 100 on the first common date when benchmark starts earlier', () => {
    const result = normalizedHistorySeries(
      [{ date: '2026-01-02', nav: 2.0 }, { date: '2026-01-05', nav: 2.2 }],
      [{ date: '2026-01-01', nav: 4000 }, { date: '2026-01-02', nav: 5000 }, { date: '2026-01-05', nav: 5500 }],
    );

    expect(result.dates).toEqual(['2026-01-01', '2026-01-02', '2026-01-05']);
    expect(result.nav).toEqual([null, 100, 110]);
    expect(result.benchmark).toEqual([80, 100, 110]);
  });

  it('returns nulls rather than inventing a base for missing or zero data', () => {
    const result = normalizedHistorySeries([], [{ date: '2026-01-01', nav: 0 }, { date: '2026-01-02', nav: 10 }]);

    expect(result.nav).toEqual([null, null]);
    expect(result.benchmark).toEqual([null, null]);
  });
});
