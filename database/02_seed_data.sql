-- ============================================================================
-- EdTech Curriculum Operations Suite - Initial Seed Data
-- ============================================================================

-- 1. Default OCI Integration Configuration
MERGE INTO edtech_oci_config t
USING (
    SELECT 'OCI_MICROSERVICE_URL' AS k, 'http://localhost:8080' AS v, 'N' AS s, 'OCI Compute/Container Python Microservice base URL' AS d FROM dual UNION ALL
    SELECT 'OCI_OBJECT_NAMESPACE', 'replace-with-tenancy-namespace', 'N', 'OCI Object Storage tenancy namespace' FROM dual UNION ALL
    SELECT 'OCI_OBJECT_BUCKET', 'edtech-curriculum-vault', 'N', 'OCI Object Storage bucket for 01..08 folders, versions, and master' FROM dual UNION ALL
    SELECT 'OCI_GENAI_REGION', 'us-chicago-1', 'N', 'OCI Generative AI service region' FROM dual UNION ALL
    SELECT 'OCI_GENAI_MODEL_ID', 'meta.llama-3.3-70b-instruct', 'N', 'Default OCI GenAI model ID (fallback: deterministic)' FROM dual UNION ALL
    SELECT 'DEFAULT_AI_MODE', 'deterministic', 'N', 'deterministic | oci_genai | openai_compatible' FROM dual
) src
ON (t.config_key = src.k)
WHEN NOT MATCHED THEN
    INSERT (config_key, config_value, is_secret, description)
    VALUES (src.k, src.v, src.s, src.d);

-- 2. Canonical 14-Agent Specification
MERGE INTO edtech_agent_spec t
USING (
    SELECT 'CANONICAL_V1' AS spec_id,
    q'~{
      "workflowRules": {
        "allReviewsMandatory": true,
        "minimumApprovalConfidence": 90,
        "allowParallelAssetReviews": true,
        "requireEvidenceForRejection": true,
        "requireEvidenceForApproval": true,
        "maxRevisionCycles": 5,
        "futureReadinessTargetYears": 3
      },
      "commonReasoningFramework": {
        "requiredQuestions": [
          "What is my role and responsibility?",
          "What evidence supports my analysis?",
          "What evidence contradicts my analysis?",
          "What assumptions am I making?",
          "What are the critical gaps or risks?",
          "How does this align with future curriculum goals?",
          "What is the student impact?",
          "What is the teacher impact?",
          "What happens if we do not fix this?",
          "Are there simpler or better alternatives?",
          "What dependencies affect this decision?",
          "Can I defend my recommendation with evidence?"
        ]
      }
    }~' AS spec_json
    FROM dual
) src
ON (t.spec_id = src.spec_id)
WHEN NOT MATCHED THEN
    INSERT (spec_id, spec_json) VALUES (src.spec_id, src.spec_json);

-- 3. Sample Curriculum Packages (Tool 1)
MERGE INTO edtech_packages t
USING (
    SELECT 'pkg-ai-literacy-g8' AS package_id,
           'AI & Data Literacy: Investigating Bias in Everyday Algorithms' AS title,
           'Computer Science & Digital Citizenship' AS subject,
           'Grade 8 (Ages 13-14)' AS grade_level,
           '["CSTA 2-IC-20: Compare tradeoffs associated with computing technologies","CSTA 2-DA-08: Collect data using computational tools","ISTE 1.3 Knowledge Constructor"]' AS standards_json,
           3 AS target_horizon_yrs,
           'planning' AS current_stage,
           'Not Started' AS workflow_status,
           1 AS revision_cycle,
           q'~{"lessonPlan":"Duration: 60 minutes. Learning Objective: Students analyze how training datasets shape automated recommendations and propose human-in-the-loop safeguards. Hook (10m): Audit a classroom music recommender dataset. Guided Inquiry (20m): Compare balanced vs. skewed sample tables. Collaborative Build (20m): Draft an Audit Card with AI-assisted reflection. Closure (10m): Transfer scenario on school library ranking.","teacherGuide":"Teacher Script & Pacing: Think-pair-share before representation bias. Differentiation: Sentence frames and pre-labeled data cards; extension rubric weight formula. Misconception Alert: Algorithms reflect dataset choices. Intervention: Worked fraction-to-percentage scaffolds.","practiceItems":"1. Calculate the 80/20 percentage split in Dataset A.\n2. Critique an AI study-assistant response lacking citations.\n3. Transfer Task: Design 3 fairness criteria for a school transit optimizer.","assessment":"Formative Checkpoints: Exit ticket (10 pts) + Peer Audit Card rubric (20 pts). Accessibility: Dyslexia-friendly spacing, alt-text tables, oral option.","answerKey":"Item 1: 80% urban / 20% rural. Item 2: Source verification constraint. Item 3: Measurable fairness metrics + human review.","designRecommendations":"Okabe-Ito colorblind-safe palette, <=35 words per card, WCAG 2.1 AA >=4.5:1 contrast, 1.5x line height."}~' AS content_json,
           q'~{"pdf":"Exported 6-page Student Workbook + Teacher Guide PDF. 11pt sans-serif typography, 0.75in margins, 4-line boxed answer spaces, tagged headings (H1-H3), 300 DPI.","images":"3 vector SVG/PNG diagrams with high-contrast labels and alt-text: Balanced vs Skewed chart, diverse classroom illustration, 1-4 feedback cycle.","figma":"Figma G8-AI-Audit-Interactive-v3: 12-column responsive grid, H1 28px / Body 16px, keyboard tab order annotated, WCAG AA contrast verified."}~' AS assets_json
    FROM dual
    UNION ALL
    SELECT 'pkg-fractions-draft-g5',
           'Fractions & Proportional Reasoning (Early Draft)',
           'Mathematics',
           'Grade 5 (Ages 10-11)',
           '["CCSS.MATH.CONTENT.5.NF.A.1: Add and subtract fractions with unlike denominators"]',
           3,
           'planning',
           'Not Started',
           1,
           q'~{"lessonPlan":"Students will add fractions today. Do 20 worksheet problems silently. Maybe watch a video if time.","teacherGuide":"Tell students to cross-multiply and memorize the rule.","practiceItems":"1) 1/2 + 1/3 = ?\n2) 3/4 + 2/5 = ?\n3) 5/6 - 1/4 = ?","assessment":"Quiz at the end of class with 10 bare computation items.","answerKey":"","designRecommendations":""}~',
           q'~{"pdf":"Single dense text sheet, 8pt font, tiny blank lines with insufficient answer space, no tags.","images":"Low-res blurry clip-art pizza image without labels or alt text.","figma":""}~'
    FROM dual
) src
ON (t.package_id = src.package_id)
WHEN NOT MATCHED THEN
    INSERT (package_id, title, subject, grade_level, standards_json, target_horizon_yrs, current_stage, workflow_status, revision_cycle, content_json, assets_json)
    VALUES (src.package_id, src.title, src.subject, src.grade_level, src.standards_json, src.target_horizon_yrs, src.current_stage, src.workflow_status, src.revision_cycle, src.content_json, src.assets_json);

-- 4. Core K-8 Math Skill Dependency Graph (Tool 4)
MERGE INTO edtech_lxd_skills t
USING (
    SELECT 'k_count_20' AS skill_id, 'Counting & Cardinality to 20' AS skill_name, 0 AS grade_num, 'Number Sense' AS domain, 'CCSS.K.CC.B.4' AS standard_code, '[]' AS prerequisites_json, 35 AS typical_minutes, 'number_line' AS visual_type, '{"objective":"Count objects with 1-to-1 correspondence to 20"}' AS payload_json FROM dual UNION ALL
    SELECT 'g1_place_value_tens', 'Place Value: Tens & Ones (within 100)', 1, 'Number Sense', 'CCSS.1.NBT.B.2', '["k_count_20"]', 45, 'base_ten', '{"objective":"Represent 2-digit numbers as tens and ones"}' FROM dual UNION ALL
    SELECT 'g1_add_no_regroup', '2-Digit Addition Without Regrouping', 1, 'Number Sense', 'CCSS.1.NBT.C.4', '["g1_place_value_tens"]', 45, 'base_ten', '{"objective":"Add 2-digit numbers without carrying"}' FROM dual UNION ALL
    SELECT 'g2_mental_make_ten', 'Mental Math: Make-a-Ten & Compensation', 2, 'Speed / Mental Math', 'CCSS.2.OA.B.2', '["g1_place_value_tens"]', 45, 'compensation_jump', '{"objective":"Use friendly numbers and compensation"}' FROM dual UNION ALL
    SELECT 'g2_add_sub_regroup', '2-Digit Addition & Subtraction With Regrouping', 2, 'Number Sense', 'CCSS.2.NBT.B.5', '["g1_add_no_regroup","g2_mental_make_ten"]', 50, 'base_ten', '{"objective":"Decompose 1 ten into 10 ones"}' FROM dual UNION ALL
    SELECT 'g2_equal_shares', 'Partitioning Shapes into Equal Shares', 2, 'Fractions', 'CCSS.2.G.A.3', '["k_count_20"]', 45, 'fraction_bar', '{"objective":"Equal-area halves, thirds, and fourths"}' FROM dual UNION ALL
    SELECT 'g3_mult_arrays', 'Multiplication Concepts & Equal-Group Arrays', 3, 'Number Sense', 'CCSS.3.OA.A.1', '["g2_add_sub_regroup"]', 50, 'area_grid', '{"objective":"Interpret products as equal-group arrays"}' FROM dual UNION ALL
    SELECT 'g3_unit_fractions', 'Unit Fractions & Number Line Benchmarks (0, 1/2, 1)', 3, 'Fractions', 'CCSS.3.NF.A.1', '["g2_equal_shares"]', 50, 'fraction_bar', '{"objective":"Understand a/b as a copies of 1/b"}' FROM dual UNION ALL
    SELECT 'g3_area_perimeter', 'Area & Perimeter of Rectangles', 3, 'Geometry', 'CCSS.3.MD.C.7', '["g3_mult_arrays"]', 50, 'area_grid', '{"objective":"Differentiate perimeter and area"}' FROM dual UNION ALL
    SELECT 'g4_equiv_fractions', 'Equivalent Fractions & Comparing Unlike Fractions', 4, 'Fractions', 'CCSS.4.NF.A.1', '["g3_unit_fractions","g3_mult_arrays"]', 55, 'fraction_bar', '{"objective":"Subdivide equal parts to show equivalence"}' FROM dual UNION ALL
    SELECT 'g4_multi_step_word', 'Multi-Step Whole-Number Word Problems', 4, 'Word Problems', 'CCSS.4.OA.A.3', '["g3_mult_arrays","g2_add_sub_regroup"]', 55, 'bar_model', '{"objective":"Model 2-step problems with Singapore bar diagrams"}' FROM dual UNION ALL
    SELECT 'g5_add_sub_fractions', 'Adding & Subtracting Unlike Fractions', 5, 'Fractions', 'CCSS.5.NF.A.1', '["g4_equiv_fractions"]', 55, 'fraction_bar', '{"objective":"Rewrite unlike fractions as same-size unit fractions"}' FROM dual UNION ALL
    SELECT 'g5_triangle_geometry', 'Classify Triangles, Angle Sums & Polygon Properties', 5, 'Geometry', 'CCSS.5.G.B.3', '["g3_area_perimeter"]', 50, 'triangle', '{"objective":"Verify triangle inequality and 180-deg angle sum"}' FROM dual UNION ALL
    SELECT 'g6_ratios_rates', 'Ratios, Unit Rates & Proportional Tables', 6, 'Word Problems', 'CCSS.6.RP.A.1', '["g4_equiv_fractions","g4_multi_step_word"]', 55, 'bar_model', '{"objective":"Scale ratios multiplicatively with tape diagrams"}' FROM dual UNION ALL
    SELECT 'g7_proportional_percent', 'Proportional Relationships & Percent Change', 7, 'Word Problems', 'CCSS.7.RP.A.2', '["g6_ratios_rates","g5_add_sub_fractions"]', 55, 'bar_model', '{"objective":"Model y=kx and shifting 100% bases"}' FROM dual UNION ALL
    SELECT 'g8_linear_pythagorean', 'Linear Equations & Pythagorean Modeling', 8, 'Geometry', 'CCSS.8.EE.B.5', '["g7_proportional_percent","g5_triangle_geometry"]', 60, 'triangle', '{"objective":"Connect slope triangles and a^2+b^2=c^2"}' FROM dual
) src
ON (t.skill_id = src.skill_id)
WHEN NOT MATCHED THEN
    INSERT (skill_id, skill_name, grade_num, domain, standard_code, prerequisites_json, typical_minutes, visual_type, payload_json)
    VALUES (src.skill_id, src.skill_name, src.grade_num, src.domain, src.standard_code, src.prerequisites_json, src.typical_minutes, src.visual_type, src.payload_json);

COMMIT;
