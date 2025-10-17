export type WorkoutListItem = {
  id: string;
  name: string;
  type: string;
  avgHr?: number;
  calories?: number;
  distanceKm?: number;
  startTime?: string;
};

export type DashboardSummary = {
  recovery: RecoverySummary;
  recentWorkouts: WorkoutListItem[];
};

export type WorkoutDetail = {
  id: string;
  name: string;
  type: string;
  avgHr?: number;
  calories?: number;
  distanceKm?: number;
  timeInZone?: { zone: string; minutes: number }[];
  streams?: { time: number[]; hr?: number[]; cadence?: number[] };
  map?: { polyline?: string };
};

export type RecoverySummary = {
  date: string;
  score: number;       // 0-100 final score
  base: number;        // base score from ACWR
  modifier: number;    // from check-in
  acute_3d: number;    // last 3 days load sum
  chronic_7d: number;  // last 7 days load avg
  load: number;        // today’s weighted load
  drivers?: string[];  // short labels
  mini_trend?: { date: string; score: number; load: number }[];
};
