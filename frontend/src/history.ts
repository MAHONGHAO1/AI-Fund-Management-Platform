export interface NavPoint {
  date: string;
  nav: number;
}

/**
 * Align NAV and benchmark by date and rebase both series to 100 at their first
 * common valid date (or rebase NAV alone when no benchmark is supplied).
 * Raw NAV (~1.9) and index levels (~4500) cannot share one axis without making
 * the fund curve look flat; anchoring on the first common date keeps both
 * curves starting at 100 on the same trading day.
 */
export function normalizedHistorySeries(nav: NavPoint[], benchmark: NavPoint[]) {
  const navByDate = new Map(nav.map((point) => [point.date, Number(point.nav)]));
  const benchmarkByDate = new Map(benchmark.map((point) => [point.date, Number(point.nav)]));
  const dates = [...new Set([...navByDate.keys(), ...benchmarkByDate.keys()])].sort();

  const isValidBase = (value: number | undefined): value is number =>
    value !== undefined && Number.isFinite(value) && value !== 0;

  const baseOf = (points: NavPoint[]) => {
    const value = points.length ? Number(points[0].nav) : NaN;
    return isValidBase(value) ? value : null;
  };

  let navBase: number | null = null;
  let benchmarkBase: number | null = null;
  if (nav.length > 0 && benchmark.length > 0) {
    const commonDate = dates.find(
      (date) => isValidBase(navByDate.get(date)) && isValidBase(benchmarkByDate.get(date)),
    );
    if (commonDate !== undefined) {
      navBase = navByDate.get(commonDate)!;
      benchmarkBase = benchmarkByDate.get(commonDate)!;
    } else {
      navBase = baseOf(nav);
      benchmarkBase = null;
    }
  } else if (nav.length > 0) {
    navBase = baseOf(nav);
  }

  const rebase = (value: number | undefined, base: number | null) => {
    if (value === undefined || base === null || !Number.isFinite(value)) return null;
    return Number(((value / base) * 100).toFixed(4));
  };

  return {
    dates,
    nav: dates.map((date) => rebase(navByDate.get(date), navBase)),
    benchmark: dates.map((date) => rebase(benchmarkByDate.get(date), benchmarkBase)),
  };
}
