"""Acceptance tests for the pay engine (HR-PAY-04, revision 8).

One timecard per test. Every case targets one clause of the policy: an exact limit of the
rule, or a combination with another rule that the clause mentions. The expected results
were produced with the reference engine.
"""
import json

import pytest

from paycalc import compute

CASES = json.loads(r'''
[
 {
  "name": "clause_2_1_round_back_at_7",
  "timecard": {
   "id": "clause_2_1_round_back_at_7",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:07",
     "out": "2031-03-03T16:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_2_1_round_back_at_7",
   "paid_minutes": 450,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 450,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 18000,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 18000
  }
 },
 {
  "name": "clause_2_1_round_forward_at_8",
  "timecard": {
   "id": "clause_2_1_round_forward_at_8",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:08",
     "out": "2031-03-03T16:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_2_1_round_forward_at_8",
   "paid_minutes": 435,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 435,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 17400,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 17400
  }
 },
 {
  "name": "clause_2_1_round_ordinary",
  "timecard": {
   "id": "clause_2_1_round_ordinary",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T07:58",
     "out": "2031-03-03T16:34",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_2_1_round_ordinary",
   "paid_minutes": 480,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 480,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 19200,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 19200
  }
 },
 {
  "name": "clause_2_1_round_to_week_end",
  "timecard": {
   "id": "clause_2_1_round_to_week_end",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-09T16:00",
     "out": "2031-03-09T23:53",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_2_1_round_to_week_end",
   "paid_minutes": 450,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 450,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 120,
   "weekend_rate_minutes": 330,
   "short_rest_minutes": 0,
   "worked_pay_cents": 19360,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 19360
  }
 },
 {
  "name": "clause_2_1_round_start_into_next_day",
  "timecard": {
   "id": "clause_2_1_round_start_into_next_day",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-04T20:00",
     "out": "2031-03-04T21:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T23:53",
     "out": "2031-03-05T02:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_2_1_round_start_into_next_day",
   "paid_minutes": 180,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 180,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 120,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 120,
   "worked_pay_cents": 7680,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 2400,
   "holiday_allowance_cents": 0,
   "gross_cents": 10080
  }
 },
 {
  "name": "clause_2_2_void_between_split_pair",
  "timecard": {
   "id": "clause_2_2_void_between_split_pair",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T11:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-03T12:00",
     "out": "2031-03-03T12:05",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-03T14:00",
     "out": "2031-03-03T17:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_2_2_void_between_split_pair",
   "paid_minutes": 360,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 360,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 14400,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 2400,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 16800
  }
 },
 {
  "name": "clause_2_2_void_call_in",
  "timecard": {
   "id": "clause_2_2_void_call_in",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T09:01",
     "out": "2031-03-03T09:06",
     "call_in": true,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_2_2_void_call_in",
   "paid_minutes": 0,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 0,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 0,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 0
  }
 },
 {
  "name": "clause_2_2_void_between_short_rest_pair",
  "timecard": {
   "id": "clause_2_2_void_between_short_rest_pair",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T14:00",
     "out": "2031-03-03T22:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T02:00",
     "out": "2031-03-04T02:05",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T05:00",
     "out": "2031-03-04T10:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_2_2_void_between_short_rest_pair",
   "paid_minutes": 750,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 750,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 120,
   "worked_pay_cents": 30000,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 2400,
   "holiday_allowance_cents": 0,
   "gross_cents": 32400
  }
 },
 {
  "name": "clause_3_1_six_hours_no_break",
  "timecard": {
   "id": "clause_3_1_six_hours_no_break",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T14:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_3_1_six_hours_no_break",
   "paid_minutes": 360,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 360,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 14400,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 14400
  }
 },
 {
  "name": "clause_3_1_six_fifteen_break",
  "timecard": {
   "id": "clause_3_1_six_fifteen_break",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T14:15",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_3_1_six_fifteen_break",
   "paid_minutes": 345,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 345,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 13800,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 13800
  }
 },
 {
  "name": "clause_3_1_break_position_in_night",
  "timecard": {
   "id": "clause_3_1_break_position_in_night",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T17:45",
     "out": "2031-03-04T01:45",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_3_1_break_position_in_night",
   "paid_minutes": 450,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 450,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 210,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 18840,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 18840
  }
 },
 {
  "name": "clause_3_2_eleven_hours_one_break",
  "timecard": {
   "id": "clause_3_2_eleven_hours_one_break",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T17:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_3_2_eleven_hours_one_break",
   "paid_minutes": 630,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 480,
   "minutes_at_1_5": 150,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 28200,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 28200
  }
 },
 {
  "name": "clause_3_2_eleven_fifteen_two_breaks",
  "timecard": {
   "id": "clause_3_2_eleven_fifteen_two_breaks",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T17:15",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_3_2_eleven_fifteen_two_breaks",
   "paid_minutes": 615,
   "meal_break_minutes": 60,
   "minutes_at_1_0": 480,
   "minutes_at_1_5": 135,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 27300,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 27300
  }
 },
 {
  "name": "clause_3_2_second_break_position",
  "timecard": {
   "id": "clause_3_2_second_break_position",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T13:00",
     "out": "2031-03-04T00:15",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_3_2_second_break_position",
   "paid_minutes": 615,
   "meal_break_minutes": 60,
   "minutes_at_1_0": 495,
   "minutes_at_1_5": 120,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 27000,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 27000
  }
 },
 {
  "name": "clause_3_3_waiver_8h",
  "timecard": {
   "id": "clause_3_3_waiver_8h",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T16:00",
     "call_in": false,
     "meal_waiver": true,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_3_3_waiver_8h",
   "paid_minutes": 480,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 480,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 19200,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 19200
  }
 },
 {
  "name": "clause_3_3_waiver_8h15",
  "timecard": {
   "id": "clause_3_3_waiver_8h15",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T16:15",
     "call_in": false,
     "meal_waiver": true,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_3_3_waiver_8h15",
   "paid_minutes": 465,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 465,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 18600,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 18600
  }
 },
 {
  "name": "clause_3_3_waiver_7h",
  "timecard": {
   "id": "clause_3_3_waiver_7h",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T15:00",
     "call_in": false,
     "meal_waiver": true,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_3_3_waiver_7h",
   "paid_minutes": 420,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 420,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 16800,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 16800
  }
 },
 {
  "name": "clause_3_3_waiver_two_breaks",
  "timecard": {
   "id": "clause_3_3_waiver_two_breaks",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T17:15",
     "call_in": false,
     "meal_waiver": true,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_3_3_waiver_two_breaks",
   "paid_minutes": 615,
   "meal_break_minutes": 60,
   "minutes_at_1_0": 480,
   "minutes_at_1_5": 135,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 27300,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 27300
  }
 },
 {
  "name": "clause_4_1_daily_levels_standard",
  "timecard": {
   "id": "clause_4_1_daily_levels_standard",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T20:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_4_1_daily_levels_standard",
   "paid_minutes": 810,
   "meal_break_minutes": 60,
   "minutes_at_1_0": 480,
   "minutes_at_1_5": 240,
   "minutes_at_2_0": 90,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 40800,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 40800
  }
 },
 {
  "name": "clause_4_1_daily_levels_compressed",
  "timecard": {
   "id": "clause_4_1_daily_levels_compressed",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "compressed",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T20:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_4_1_daily_levels_compressed",
   "paid_minutes": 810,
   "meal_break_minutes": 60,
   "minutes_at_1_0": 600,
   "minutes_at_1_5": 120,
   "minutes_at_2_0": 90,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 38400,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 38400
  }
 },
 {
  "name": "clause_4_1_daily_count_shared",
  "timecard": {
   "id": "clause_4_1_daily_count_shared",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T11:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-03T13:00",
     "out": "2031-03-03T19:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_4_1_daily_count_shared",
   "paid_minutes": 660,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 480,
   "minutes_at_1_5": 180,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 30000,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 30000
  }
 },
 {
  "name": "clause_1_2_midnight_split",
  "timecard": {
   "id": "clause_1_2_midnight_split",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T16:00",
     "out": "2031-03-04T04:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_1_2_midnight_split",
   "paid_minutes": 660,
   "meal_break_minutes": 60,
   "minutes_at_1_0": 660,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 330,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 27720,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 27720
  }
 },
 {
  "name": "clause_4_2_weekly_limit",
  "timecard": {
   "id": "clause_4_2_weekly_limit",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T15:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T06:00",
     "out": "2031-03-04T15:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-05T06:00",
     "out": "2031-03-05T15:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-06T06:00",
     "out": "2031-03-06T15:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-07T06:00",
     "out": "2031-03-07T15:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-08T08:00",
     "out": "2031-03-08T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_4_2_weekly_limit",
   "paid_minutes": 2940,
   "meal_break_minutes": 150,
   "minutes_at_1_0": 2400,
   "minutes_at_1_5": 540,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 240,
   "short_rest_minutes": 0,
   "worked_pay_cents": 129360,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 129360
  }
 },
 {
  "name": "clause_4_2_weekly_only_straight_counts",
  "timecard": {
   "id": "clause_4_2_weekly_only_straight_counts",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T15:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T06:00",
     "out": "2031-03-04T15:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-05T06:00",
     "out": "2031-03-05T15:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-06T06:00",
     "out": "2031-03-06T15:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-07T08:00",
     "out": "2031-03-07T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-08T08:00",
     "out": "2031-03-08T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_4_2_weekly_only_straight_counts",
   "paid_minutes": 2880,
   "meal_break_minutes": 150,
   "minutes_at_1_0": 2400,
   "minutes_at_1_5": 480,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 240,
   "short_rest_minutes": 0,
   "worked_pay_cents": 125760,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 125760
  }
 },
 {
  "name": "clause_4_3_seventh_day",
  "timecard": {
   "id": "clause_4_3_seventh_day",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T08:00",
     "out": "2031-03-04T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-05T08:00",
     "out": "2031-03-05T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-06T08:00",
     "out": "2031-03-06T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-07T08:00",
     "out": "2031-03-07T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-08T08:00",
     "out": "2031-03-08T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-09T08:00",
     "out": "2031-03-09T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_4_3_seventh_day",
   "paid_minutes": 1680,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 1440,
   "minutes_at_1_5": 240,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 480,
   "short_rest_minutes": 0,
   "worked_pay_cents": 73600,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 73600
  }
 },
 {
  "name": "clause_4_3_seventh_day_compressed_long_sunday",
  "timecard": {
   "id": "clause_4_3_seventh_day_compressed_long_sunday",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "compressed",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T08:00",
     "out": "2031-03-04T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-05T08:00",
     "out": "2031-03-05T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-06T08:00",
     "out": "2031-03-06T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-07T08:00",
     "out": "2031-03-07T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-08T08:00",
     "out": "2031-03-08T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-09T06:00",
     "out": "2031-03-09T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_4_3_seventh_day_compressed_long_sunday",
   "paid_minutes": 2040,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 1440,
   "minutes_at_1_5": 480,
   "minutes_at_2_0": 120,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 840,
   "short_rest_minutes": 0,
   "worked_pay_cents": 99200,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 99200
  }
 },
 {
  "name": "clause_4_3_training_only_day_breaks_seventh",
  "timecard": {
   "id": "clause_4_3_training_only_day_breaks_seventh",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T08:00",
     "out": "2031-03-04T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-05T08:00",
     "out": "2031-03-05T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": true
    },
    {
     "in": "2031-03-06T08:00",
     "out": "2031-03-06T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-07T08:00",
     "out": "2031-03-07T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-08T08:00",
     "out": "2031-03-08T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-09T08:00",
     "out": "2031-03-09T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_4_3_training_only_day_breaks_seventh",
   "paid_minutes": 1680,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 1680,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 480,
   "short_rest_minutes": 0,
   "worked_pay_cents": 68480,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 68480
  }
 },
 {
  "name": "clause_4_4_seventh_day_training_sunday_counts",
  "timecard": {
   "id": "clause_4_4_seventh_day_training_sunday_counts",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T08:00",
     "out": "2031-03-04T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-05T08:00",
     "out": "2031-03-05T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-06T08:00",
     "out": "2031-03-06T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-07T08:00",
     "out": "2031-03-07T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-08T08:00",
     "out": "2031-03-08T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-09T06:00",
     "out": "2031-03-09T10:00",
     "call_in": false,
     "meal_waiver": false,
     "training": true
    },
    {
     "in": "2031-03-09T12:00",
     "out": "2031-03-09T18:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_4_4_seventh_day_training_sunday_counts",
   "paid_minutes": 2040,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 1680,
   "minutes_at_1_5": 240,
   "minutes_at_2_0": 120,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 600,
   "short_rest_minutes": 0,
   "worked_pay_cents": 93440,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 93440
  }
 },
 {
  "name": "clause_4_4_training_long_day",
  "timecard": {
   "id": "clause_4_4_training_long_day",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T18:30",
     "call_in": false,
     "meal_waiver": false,
     "training": true
    }
   ]
  },
  "expected": {
   "id": "clause_4_4_training_long_day",
   "paid_minutes": 690,
   "meal_break_minutes": 60,
   "minutes_at_1_0": 690,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 27600,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 27600
  }
 },
 {
  "name": "clause_4_4_training_counts_weekly",
  "timecard": {
   "id": "clause_4_4_training_counts_weekly",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": true
    },
    {
     "in": "2031-03-04T06:00",
     "out": "2031-03-04T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": true
    },
    {
     "in": "2031-03-05T06:00",
     "out": "2031-03-05T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": true
    },
    {
     "in": "2031-03-06T06:00",
     "out": "2031-03-06T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": true
    },
    {
     "in": "2031-03-07T06:00",
     "out": "2031-03-07T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-08T08:00",
     "out": "2031-03-08T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_4_4_training_counts_weekly",
   "paid_minutes": 3240,
   "meal_break_minutes": 150,
   "minutes_at_1_0": 2880,
   "minutes_at_1_5": 360,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 240,
   "short_rest_minutes": 0,
   "worked_pay_cents": 137760,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 137760
  }
 },
 {
  "name": "clause_4_4_training_night",
  "timecard": {
   "id": "clause_4_4_training_night",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T22:00",
     "out": "2031-03-04T04:00",
     "call_in": false,
     "meal_waiver": false,
     "training": true
    }
   ]
  },
  "expected": {
   "id": "clause_4_4_training_night",
   "paid_minutes": 360,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 360,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 14400,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 14400
  }
 },
 {
  "name": "clause_4_4_training_on_holiday",
  "timecard": {
   "id": "clause_4_4_training_on_holiday",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [
    "2031-03-04"
   ],
   "shifts": [
    {
     "in": "2031-03-04T08:00",
     "out": "2031-03-04T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": true
    }
   ]
  },
  "expected": {
   "id": "clause_4_4_training_on_holiday",
   "paid_minutes": 240,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 240,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 9600,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 19200,
   "gross_cents": 28800
  }
 },
 {
  "name": "clause_6_4_training_weekend",
  "timecard": {
   "id": "clause_6_4_training_weekend",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-08T08:00",
     "out": "2031-03-08T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": true
    }
   ]
  },
  "expected": {
   "id": "clause_6_4_training_weekend",
   "paid_minutes": 240,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 240,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 9600,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 9600
  }
 },
 {
  "name": "clause_5_3_holiday_plain",
  "timecard": {
   "id": "clause_5_3_holiday_plain",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [
    "2031-03-04"
   ],
   "shifts": [
    {
     "in": "2031-03-04T08:00",
     "out": "2031-03-04T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_5_3_holiday_plain",
   "paid_minutes": 480,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 0,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 480,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 38400,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 38400
  }
 },
 {
  "name": "clause_5_2_holiday_minority_no_uplift",
  "timecard": {
   "id": "clause_5_2_holiday_minority_no_uplift",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [
    "2031-03-04"
   ],
   "shifts": [
    {
     "in": "2031-03-03T20:00",
     "out": "2031-03-04T02:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_5_2_holiday_minority_no_uplift",
   "paid_minutes": 360,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 360,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 240,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 15360,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 19200,
   "gross_cents": 34560
  }
 },
 {
  "name": "clause_5_3_holiday_majority_uplifts_all",
  "timecard": {
   "id": "clause_5_3_holiday_majority_uplifts_all",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [
    "2031-03-04"
   ],
   "shifts": [
    {
     "in": "2031-03-03T22:00",
     "out": "2031-03-04T04:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_5_3_holiday_majority_uplifts_all",
   "paid_minutes": 360,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 0,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 360,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 360,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 31680,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 31680
  }
 },
 {
  "name": "clause_5_2_holiday_tie_starting_off_holiday",
  "timecard": {
   "id": "clause_5_2_holiday_tie_starting_off_holiday",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [
    "2031-03-04"
   ],
   "shifts": [
    {
     "in": "2031-03-03T21:00",
     "out": "2031-03-04T03:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_5_2_holiday_tie_starting_off_holiday",
   "paid_minutes": 360,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 360,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 300,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 15600,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 19200,
   "gross_cents": 34800
  }
 },
 {
  "name": "clause_5_2_holiday_tie_starting_on_holiday",
  "timecard": {
   "id": "clause_5_2_holiday_tie_starting_on_holiday",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [
    "2031-03-03"
   ],
   "shifts": [
    {
     "in": "2031-03-03T21:00",
     "out": "2031-03-04T03:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_5_2_holiday_tie_starting_on_holiday",
   "paid_minutes": 360,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 0,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 360,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 300,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 31200,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 31200
  }
 },
 {
  "name": "clause_5_3_holiday_double_at_2_5",
  "timecard": {
   "id": "clause_5_3_holiday_double_at_2_5",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [
    "2031-03-03"
   ],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T20:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_5_3_holiday_double_at_2_5",
   "paid_minutes": 810,
   "meal_break_minutes": 60,
   "minutes_at_1_0": 0,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 720,
   "minutes_at_2_5": 90,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 66600,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 66600
  }
 },
 {
  "name": "clause_5_4_allowance_plain",
  "timecard": {
   "id": "clause_5_4_allowance_plain",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [
    "2031-03-05"
   ],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_5_4_allowance_plain",
   "paid_minutes": 480,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 480,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 19200,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 19200,
   "gross_cents": 38400
  }
 },
 {
  "name": "clause_5_4_allowance_credit",
  "timecard": {
   "id": "clause_5_4_allowance_credit",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [
    "2031-03-05"
   ],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T06:00",
     "out": "2031-03-04T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-06T08:00",
     "out": "2031-03-06T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-07T08:00",
     "out": "2031-03-07T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-08T08:00",
     "out": "2031-03-08T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_5_4_allowance_credit",
   "paid_minutes": 2400,
   "meal_break_minutes": 120,
   "minutes_at_1_0": 1920,
   "minutes_at_1_5": 480,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 240,
   "short_rest_minutes": 0,
   "worked_pay_cents": 106560,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 19200,
   "gross_cents": 125760
  }
 },
 {
  "name": "clause_5_4_allowance_credit_timing",
  "timecard": {
   "id": "clause_5_4_allowance_credit_timing",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [
    "2031-03-08"
   ],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T08:00",
     "out": "2031-03-04T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-05T08:00",
     "out": "2031-03-05T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-06T08:00",
     "out": "2031-03-06T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-07T08:00",
     "out": "2031-03-07T16:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_5_4_allowance_credit_timing",
   "paid_minutes": 2400,
   "meal_break_minutes": 150,
   "minutes_at_1_0": 2400,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 96000,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 19200,
   "gross_cents": 115200
  }
 },
 {
  "name": "clause_5_4_allowance_after_rate_change",
  "timecard": {
   "id": "clause_5_4_allowance_after_rate_change",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": {
    "effective": "2031-03-06",
    "base_rate_cents": 2800
   },
   "schedule": "standard",
   "holidays": [
    "2031-03-04",
    "2031-03-07"
   ],
   "shifts": []
  },
  "expected": {
   "id": "clause_5_4_allowance_after_rate_change",
   "paid_minutes": 0,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 0,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 0,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 41600,
   "gross_cents": 41600
  }
 },
 {
  "name": "clause_5_4_holiday_shift_over_two_holidays",
  "timecard": {
   "id": "clause_5_4_holiday_shift_over_two_holidays",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [
    "2031-03-04",
    "2031-03-05"
   ],
   "shifts": [
    {
     "in": "2031-03-04T20:00",
     "out": "2031-03-05T02:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_5_4_holiday_shift_over_two_holidays",
   "paid_minutes": 360,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 0,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 360,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 240,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 30720,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 30720
  }
 },
 {
  "name": "clause_5_4_holiday_shift_from_previous_evening",
  "timecard": {
   "id": "clause_5_4_holiday_shift_from_previous_evening",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [
    "2031-03-04"
   ],
   "shifts": [
    {
     "in": "2031-03-03T23:00",
     "out": "2031-03-04T06:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_5_4_holiday_shift_from_previous_evening",
   "paid_minutes": 390,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 0,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 390,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 390,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 34320,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 34320
  }
 },
 {
  "name": "clause_6_3_night_plain",
  "timecard": {
   "id": "clause_6_3_night_plain",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T22:00",
     "out": "2031-03-04T06:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_6_3_night_plain",
   "paid_minutes": 450,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 450,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 450,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 19800,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 19800
  }
 },
 {
  "name": "clause_6_2_night_exactly_120",
  "timecard": {
   "id": "clause_6_2_night_exactly_120",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T20:00",
     "out": "2031-03-04T00:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_6_2_night_exactly_120",
   "paid_minutes": 240,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 240,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 120,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 10080,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 10080
  }
 },
 {
  "name": "clause_6_2_night_105",
  "timecard": {
   "id": "clause_6_2_night_105",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T20:00",
     "out": "2031-03-03T23:45",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_6_2_night_105",
   "paid_minutes": 225,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 225,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 9000,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 9000
  }
 },
 {
  "name": "clause_6_2_night_across_midnight_added",
  "timecard": {
   "id": "clause_6_2_night_across_midnight_added",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T22:30",
     "out": "2031-03-04T01:30",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_6_2_night_across_midnight_added",
   "paid_minutes": 180,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 180,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 180,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 7920,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 7920
  }
 },
 {
  "name": "clause_6_2_night_break_in_window",
  "timecard": {
   "id": "clause_6_2_night_break_in_window",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T18:00",
     "out": "2031-03-04T00:15",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_6_2_night_break_in_window",
   "paid_minutes": 345,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 345,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 13800,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 13800
  }
 },
 {
  "name": "clause_6_1_night_monday_morning",
  "timecard": {
   "id": "clause_6_1_night_monday_morning",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T02:00",
     "out": "2031-03-03T08:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_6_1_night_monday_morning",
   "paid_minutes": 360,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 360,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 240,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 15360,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 15360
  }
 },
 {
  "name": "clause_6_1_night_sunday_evening",
  "timecard": {
   "id": "clause_6_1_night_sunday_evening",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-09T20:00",
     "out": "2031-03-09T23:53",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_6_1_night_sunday_evening",
   "paid_minutes": 240,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 240,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 120,
   "weekend_rate_minutes": 120,
   "short_rest_minutes": 0,
   "worked_pay_cents": 10400,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 10400
  }
 },
 {
  "name": "clause_7_night_overtime_multiplied",
  "timecard": {
   "id": "clause_7_night_overtime_multiplied",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T12:00",
     "out": "2031-03-04T02:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_7_night_overtime_multiplied",
   "paid_minutes": 780,
   "meal_break_minutes": 60,
   "minutes_at_1_0": 600,
   "minutes_at_1_5": 180,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 240,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 36000,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 36000
  }
 },
 {
  "name": "clause_6_4_weekend_plain",
  "timecard": {
   "id": "clause_6_4_weekend_plain",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-08T08:00",
     "out": "2031-03-08T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_6_4_weekend_plain",
   "paid_minutes": 240,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 240,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 240,
   "short_rest_minutes": 0,
   "worked_pay_cents": 10240,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 10240
  }
 },
 {
  "name": "clause_6_4_weekend_night_not_combined",
  "timecard": {
   "id": "clause_6_4_weekend_night_not_combined",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-07T20:00",
     "out": "2031-03-08T04:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_6_4_weekend_night_not_combined",
   "paid_minutes": 450,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 450,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 330,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 19320,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 19320
  }
 },
 {
  "name": "clause_6_4_weekend_by_minute",
  "timecard": {
   "id": "clause_6_4_weekend_by_minute",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-07T22:00",
     "out": "2031-03-08T08:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_6_4_weekend_by_minute",
   "paid_minutes": 570,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 570,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 450,
   "weekend_rate_minutes": 120,
   "short_rest_minutes": 0,
   "worked_pay_cents": 24920,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 24920
  }
 },
 {
  "name": "clause_6_4_weekend_in_window_not_qualifying",
  "timecard": {
   "id": "clause_6_4_weekend_in_window_not_qualifying",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-08T21:00",
     "out": "2031-03-08T23:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_6_4_weekend_in_window_not_qualifying",
   "paid_minutes": 120,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 120,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 120,
   "short_rest_minutes": 0,
   "worked_pay_cents": 5120,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 5120
  }
 },
 {
  "name": "clause_8_1_call_in_short",
  "timecard": {
   "id": "clause_8_1_call_in_short",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T09:00",
     "out": "2031-03-03T10:00",
     "call_in": true,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_8_1_call_in_short",
   "paid_minutes": 60,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 0,
   "minutes_at_1_5": 60,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 3600,
   "call_in_topup_cents": 6000,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 9600
  }
 },
 {
  "name": "clause_8_1_call_in_2h30",
  "timecard": {
   "id": "clause_8_1_call_in_2h30",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T09:00",
     "out": "2031-03-03T11:30",
     "call_in": true,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_8_1_call_in_2h30",
   "paid_minutes": 150,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 0,
   "minutes_at_1_5": 150,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 9000,
   "call_in_topup_cents": 600,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 9600
  }
 },
 {
  "name": "clause_8_1_call_in_long_no_topup",
  "timecard": {
   "id": "clause_8_1_call_in_long_no_topup",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T14:00",
     "call_in": true,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_8_1_call_in_long_no_topup",
   "paid_minutes": 360,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 0,
   "minutes_at_1_5": 360,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 21600,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 21600
  }
 },
 {
  "name": "clause_8_1_call_in_over_rate_change",
  "timecard": {
   "id": "clause_8_1_call_in_over_rate_change",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": {
    "effective": "2031-03-04",
    "base_rate_cents": 3200
   },
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T23:00",
     "out": "2031-03-04T00:30",
     "call_in": true,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_8_1_call_in_over_rate_change",
   "paid_minutes": 90,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 0,
   "minutes_at_1_5": 90,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 6000,
   "call_in_topup_cents": 3600,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 9600
  }
 },
 {
  "name": "clause_8_3_call_in_training",
  "timecard": {
   "id": "clause_8_3_call_in_training",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T09:00",
     "out": "2031-03-03T11:00",
     "call_in": true,
     "meal_waiver": false,
     "training": true
    }
   ]
  },
  "expected": {
   "id": "clause_8_3_call_in_training",
   "paid_minutes": 120,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 120,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 4800,
   "call_in_topup_cents": 4800,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 9600
  }
 },
 {
  "name": "clause_8_3_call_in_holiday",
  "timecard": {
   "id": "clause_8_3_call_in_holiday",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [
    "2031-03-03"
   ],
   "shifts": [
    {
     "in": "2031-03-03T09:00",
     "out": "2031-03-03T10:00",
     "call_in": true,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_8_3_call_in_holiday",
   "paid_minutes": 60,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 0,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 60,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 4800,
   "call_in_topup_cents": 4800,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 9600
  }
 },
 {
  "name": "clause_9_2_split_plain",
  "timecard": {
   "id": "clause_9_2_split_plain",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T11:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-03T13:15",
     "out": "2031-03-03T16:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_9_2_split_plain",
   "paid_minutes": 345,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 345,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 13800,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 2400,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 16200
  }
 },
 {
  "name": "clause_9_2_split_exactly_2h",
  "timecard": {
   "id": "clause_9_2_split_exactly_2h",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T11:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-03T13:00",
     "out": "2031-03-03T16:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_9_2_split_exactly_2h",
   "paid_minutes": 360,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 360,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 14400,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 14400
  }
 },
 {
  "name": "clause_9_3_split_with_call_in",
  "timecard": {
   "id": "clause_9_3_split_with_call_in",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T08:00",
     "out": "2031-03-03T11:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-03T14:00",
     "out": "2031-03-03T16:00",
     "call_in": true,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_9_3_split_with_call_in",
   "paid_minutes": 300,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 180,
   "minutes_at_1_5": 120,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 14400,
   "call_in_topup_cents": 2400,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 16800
  }
 },
 {
  "name": "clause_9_3_split_call_in_between",
  "timecard": {
   "id": "clause_9_3_split_call_in_between",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T08:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-03T09:00",
     "out": "2031-03-03T10:00",
     "call_in": true,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-03T12:00",
     "out": "2031-03-03T14:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_9_3_split_call_in_between",
   "paid_minutes": 300,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 240,
   "minutes_at_1_5": 60,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 13200,
   "call_in_topup_cents": 6000,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 19200
  }
 },
 {
  "name": "clause_9_4_split_three_shifts_once",
  "timecard": {
   "id": "clause_9_4_split_three_shifts_once",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T08:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-03T10:15",
     "out": "2031-03-03T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-03T14:15",
     "out": "2031-03-03T16:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_9_4_split_three_shifts_once",
   "paid_minutes": 330,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 330,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 13200,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 2400,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 15600
  }
 },
 {
  "name": "clause_9_2_split_after_rate_change",
  "timecard": {
   "id": "clause_9_2_split_after_rate_change",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": {
    "effective": "2031-03-05",
    "base_rate_cents": 3200
   },
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-06T08:00",
     "out": "2031-03-06T11:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-06T13:15",
     "out": "2031-03-06T16:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_9_2_split_after_rate_change",
   "paid_minutes": 345,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 345,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 18400,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 3200,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 21600
  }
 },
 {
  "name": "clause_9_2_no_split_across_days",
  "timecard": {
   "id": "clause_9_2_no_split_across_days",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T20:00",
     "out": "2031-03-03T22:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T01:00",
     "out": "2031-03-04T03:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_9_2_no_split_across_days",
   "paid_minutes": 240,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 240,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 120,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 120,
   "worked_pay_cents": 10080,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 2400,
   "holiday_allowance_cents": 0,
   "gross_cents": 12480
  }
 },
 {
  "name": "clause_10_2_short_rest_plain",
  "timecard": {
   "id": "clause_10_2_short_rest_plain",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T14:00",
     "out": "2031-03-03T22:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T05:00",
     "out": "2031-03-04T13:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_10_2_short_rest_plain",
   "paid_minutes": 900,
   "meal_break_minutes": 60,
   "minutes_at_1_0": 900,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 120,
   "worked_pay_cents": 36000,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 2400,
   "holiday_allowance_cents": 0,
   "gross_cents": 38400
  }
 },
 {
  "name": "clause_10_1_short_rest_exactly_9h",
  "timecard": {
   "id": "clause_10_1_short_rest_exactly_9h",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T14:00",
     "out": "2031-03-03T22:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T07:00",
     "out": "2031-03-04T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_10_1_short_rest_exactly_9h",
   "paid_minutes": 750,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 750,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 30000,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 30000
  }
 },
 {
  "name": "clause_10_3_short_rest_same_day_none",
  "timecard": {
   "id": "clause_10_3_short_rest_same_day_none",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T06:00",
     "out": "2031-03-03T09:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-03T10:00",
     "out": "2031-03-03T13:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_10_3_short_rest_same_day_none",
   "paid_minutes": 360,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 360,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 14400,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 14400
  }
 },
 {
  "name": "clause_10_1_short_rest_previous_ends_next_day",
  "timecard": {
   "id": "clause_10_1_short_rest_previous_ends_next_day",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T20:00",
     "out": "2031-03-04T02:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T08:00",
     "out": "2031-03-04T12:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_10_1_short_rest_previous_ends_next_day",
   "paid_minutes": 600,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 600,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 240,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 180,
   "worked_pay_cents": 24960,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 3600,
   "holiday_allowance_cents": 0,
   "gross_cents": 28560
  }
 },
 {
  "name": "clause_10_2_short_rest_after_rate_change",
  "timecard": {
   "id": "clause_10_2_short_rest_after_rate_change",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": {
    "effective": "2031-03-04",
    "base_rate_cents": 3200
   },
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T14:00",
     "out": "2031-03-03T22:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T05:00",
     "out": "2031-03-04T13:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_10_2_short_rest_after_rate_change",
   "paid_minutes": 900,
   "meal_break_minutes": 60,
   "minutes_at_1_0": 900,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 120,
   "worked_pay_cents": 42000,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 3200,
   "holiday_allowance_cents": 0,
   "gross_cents": 45200
  }
 },
 {
  "name": "clause_10_4_short_rest_holiday_shift",
  "timecard": {
   "id": "clause_10_4_short_rest_holiday_shift",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [
    "2031-03-04"
   ],
   "shifts": [
    {
     "in": "2031-03-03T14:00",
     "out": "2031-03-03T22:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T05:00",
     "out": "2031-03-04T13:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_10_4_short_rest_holiday_shift",
   "paid_minutes": 900,
   "meal_break_minutes": 60,
   "minutes_at_1_0": 450,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 450,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 54000,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 54000
  }
 },
 {
  "name": "clause_10_2_short_rest_with_break",
  "timecard": {
   "id": "clause_10_2_short_rest_with_break",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": [
    {
     "in": "2031-03-03T20:00",
     "out": "2031-03-04T00:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    },
    {
     "in": "2031-03-04T02:00",
     "out": "2031-03-04T10:00",
     "call_in": false,
     "meal_waiver": false,
     "training": false
    }
   ]
  },
  "expected": {
   "id": "clause_10_2_short_rest_with_break",
   "paid_minutes": 690,
   "meal_break_minutes": 30,
   "minutes_at_1_0": 690,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 360,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 390,
   "worked_pay_cents": 29040,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 7800,
   "holiday_allowance_cents": 0,
   "gross_cents": 36840
  }
 },
 {
  "name": "clause_11_2_empty_week",
  "timecard": {
   "id": "clause_11_2_empty_week",
   "week_start": "2031-03-03",
   "base_rate_cents": 2400,
   "rate_change": null,
   "schedule": "standard",
   "holidays": [],
   "shifts": []
  },
  "expected": {
   "id": "clause_11_2_empty_week",
   "paid_minutes": 0,
   "meal_break_minutes": 0,
   "minutes_at_1_0": 0,
   "minutes_at_1_5": 0,
   "minutes_at_2_0": 0,
   "minutes_at_2_5": 0,
   "night_rate_minutes": 0,
   "weekend_rate_minutes": 0,
   "short_rest_minutes": 0,
   "worked_pay_cents": 0,
   "call_in_topup_cents": 0,
   "split_shift_premium_cents": 0,
   "short_rest_premium_cents": 0,
   "holiday_allowance_cents": 0,
   "gross_cents": 0
  }
 }
]
''')


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_timecard(case):
    assert compute(case["timecard"]) == case["expected"]
