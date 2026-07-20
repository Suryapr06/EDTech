CREATE OR REPLACE PACKAGE BODY PKG_HRMS_PAYROLL AS

  PROCEDURE COMPUTE_ACTING_ALLOWANCE (
    p_acting_type   IN VARCHAR2,
    p_initial_basic IN NUMBER,
    p_actual_basic  IN NUMBER,
    p_increment_sum IN NUMBER,
    p_top_salary    IN NUMBER,
    p_allowance_pct IN NUMBER,
    p_allowance     OUT NUMBER,
    p_rule_applied  OUT VARCHAR2
  ) IS
    v_base NUMBER := 0;
    v_diff NUMBER := 0;
    v_pct  NUMBER := COALESCE(p_allowance_pct, 100) / 100;
  BEGIN
    IF p_acting_type = 'Vacant Position' THEN
      v_base := p_increment_sum;
      p_rule_applied := 'Vacant position: three increments at points reached = Rs ' || TO_CHAR(p_increment_sum);
      
      IF p_top_salary > 0 AND (p_actual_basic + p_increment_sum) > p_top_salary THEN
        v_base := GREATEST(p_top_salary - p_actual_basic, 0);
        p_rule_applied := 'Vacant position: revised basic exceeds top salary Rs ' || TO_CHAR(p_top_salary) || 
                          ' -> allowance base = Top - Actual = Rs ' || TO_CHAR(v_base);
      END IF;
      
    ELSIF p_acting_type = 'Replacement' THEN
      v_diff := p_initial_basic - p_actual_basic;
      v_base := GREATEST(v_diff, p_increment_sum);
      p_rule_applied := 'Replacement: Diff (Initial - Actual) = Rs ' || TO_CHAR(v_diff) || 
                        ' vs Three increments = Rs ' || TO_CHAR(p_increment_sum) || 
                        ' -> higher value selected = Rs ' || TO_CHAR(v_base);
      
      IF (p_actual_basic + p_increment_sum) > p_initial_basic THEN
        v_base := v_diff;
        p_rule_applied := 'Replacement: Actual + 3 increments (Rs ' || TO_CHAR(p_actual_basic + p_increment_sum) || 
                          ') exceeds Initial Basic of position (Rs ' || TO_CHAR(p_initial_basic) || 
                          ') -> system uses the Difference = Rs ' || TO_CHAR(v_diff) || 
                          '. Alert raised to Approver; justification required in Remarks.';
      END IF;
    ELSE
      p_rule_applied := 'Unknown Acting Type';
    END IF;

    p_allowance := ROUND(v_base * v_pct, 2);
  END COMPUTE_ACTING_ALLOWANCE;

  FUNCTION COMPUTE_BUS_FARE (
    p_car_reg_no   IN VARCHAR2,
    p_daily_rate   IN NUMBER,
    p_working_days IN NUMBER
  ) RETURN NUMBER IS
  BEGIN
    IF p_car_reg_no IS NULL AND p_daily_rate IS NOT NULL AND p_daily_rate > 0 THEN
      RETURN ROUND(p_daily_rate * COALESCE(p_working_days, 22), 2);
    ELSE
      RETURN NULL;
    END IF;
  END COMPUTE_BUS_FARE;

  PROCEDURE COMPUTE_LEAVING_BENEFITS (
    p_gross_salary   IN NUMBER,
    p_basic_salary   IN NUMBER,
    p_divisor        IN NUMBER,
    p_acc_sick_leave IN NUMBER,
    p_adv_sick_leave IN NUMBER,
    p_years_service  IN NUMBER,
    p_sick_refund    OUT NUMBER,
    p_eoyb_pct       OUT NUMBER,
    p_recovery       OUT NUMBER,
    p_passage_amt    OUT NUMBER,
    p_total_earnings OUT NUMBER
  ) IS
    v_acc_sl     NUMBER := LEAST(COALESCE(p_acc_sick_leave, 0), 120);
    v_adv_sl     NUMBER := COALESCE(p_adv_sick_leave, 0);
    v_div        NUMBER := COALESCE(p_divisor, 26);
    v_daily_rate NUMBER := p_gross_salary / v_div;
    v_sl_value   NUMBER := v_daily_rate * v_acc_sl;
  BEGIN
    -- 1. Determine EOYB percentage based on continuous service YOS
    IF p_years_service <= 5 THEN
      p_eoyb_pct := 10;
    ELSIF p_years_service <= 10 THEN
      p_eoyb_pct := 12;
    ELSIF p_years_service <= 15 THEN
      p_eoyb_pct := 15;
    ELSE
      p_eoyb_pct := 18;
    END IF;

    -- 2. Sick leave refund (payout = refund + pro-rated EOYB)
    p_sick_refund := ROUND(v_sl_value + (v_sl_value * (p_eoyb_pct / 100)), 2);

    -- 3. Advance sick leave recovery
    p_recovery := ROUND(v_daily_rate * v_adv_sl, 2);

    -- 4. Passage benefit (5% of Annual Gross if continuous service >= 10 yrs OR basic >= 32,675)
    IF p_years_service >= 10 OR p_basic_salary >= 32675 THEN
      p_passage_amt := ROUND(0.05 * (p_gross_salary * 12), 2);
    ELSE
      p_passage_amt := 0;
    END IF;

    -- 5. Total earnings (Sick Refund - Recovery + Passage Benefit)
    p_total_earnings := p_sick_refund - p_recovery + p_passage_amt;
  END COMPUTE_LEAVING_BENEFITS;

END PKG_HRMS_PAYROLL;
/
