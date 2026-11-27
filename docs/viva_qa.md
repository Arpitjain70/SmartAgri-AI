# Viva Questions and Answers — SmartAgri AI

1. **Q: What is the main research improvement over your original interim paper?**
   **A:** Our interim paper only proposed an architecture without datasets, experiments, or software. We transformed it into a complete experimental implementation by: (i) benchmarking 6 ML classifiers with leakage-controlled 5-fold CV and held-out testing ($N=440$), (ii) adding local/global SHAP explainability and Mahalanobis OOD detection, (iii) grounding irrigation demand in FAO-56 Penman-Monteith $ET_0$ and Table-12 $K_c$ instead of arbitrary rules, (iv) verifying the 27-rule Mamdani FIS formally and against real 2024 NASA POWER weather and 3,000 Mendeley IoT logs, and (v) deploying a full-stack React + FastAPI + PDF platform.

2. **Q: Why did you NOT merge the Kaggle Crop Recommendation dataset and the Mendeley IoT dataset into one table?**
   **A:** They measure disjoint entities: Kaggle has `N, P, K, pH, T, RH, seasonal rainfall -> crop` without coordinates or timestamps, whereas Mendeley has `soil moisture, T, RH -> motor on/off` without NPK or crop labels. Merging them would fabricate relationships and cause data leakage. Keeping them modular preserves physical validity and explicit data provenance.

3. **Q: Why was Random Forest selected over XGBoost or Gradient Boosting?**
   **A:** Model selection was performed strictly on training-only 5-fold cross-validation Macro-F1 (to prevent test-set leakage). Random Forest achieved the highest CV Macro-F1 ($0.9949 \pm 0.0052$) and also achieved the highest held-out test Macro-F1 ($0.9932$, only 3 errors out of 440).

4. **Q: What were the 3 misclassified test samples, and what did error analysis reveal?**
   **A:** Row 789 (`blackgram` → `maize`), Row 838 (`lentil` → `mothbeans`), and Row 83 (`rice` → `jute`). In all 3 cases, the true crop was the model's runner-up candidate, which validates our UI design of presenting top-3 alternatives and class probabilities.

5. **Q: How do you prevent the ML model from giving misleading answers on unusual soil/weather inputs?**
   **A:** We compute univariate training min/max and 1st–99th percentile bounds alongside multivariate Mahalanobis distance $D_M(\mathbf{x})$. Inputs exceeding $D_{P99}$ or training bounds trigger an explicit Out-of-Distribution warning banner in the UI and PDF report.

6. **Q: Why use FAO-56 Penman-Monteith instead of just passing temperature to fuzzy rules?**
   **A:** Temperature alone ignores solar radiation, wind speed, relative humidity (vapor pressure deficit), and crop-specific phenology ($K_c$). FAO-56 Penman-Monteith computes physically grounded $ET_0$, and $ET_c = K_c \times ET_0$ captures crop water demand across `initial`, `development`, `mid_season`, and `late_season` stages.

7. **Q: What is the difference between Irrigation Urgency, Net Irrigation Requirement, and Gross Application?**
   **A:** *Irrigation Urgency* ($0\text{--}100$) is a unitless Mamdani fuzzy advisory score combining moisture, effective rain, and $ET_c$. *Net Requirement* ($ET_c - P_{\text{eff}}$, mm/day) is the physical crop water deficit. *Gross Application* ($I_{\text{net}}/\eta$, mm/day or L/ha) adjusts for system efficiency (e.g., 90% drip vs. 50% flood) and is intentionally omitted if the user does not specify an irrigation method.

8. **Q: Why did your formal monotonicity check observe 3 small moisture dips and 12 small $ET_c$ dips?**
   **A:** That is a known mathematical property of Mamdani min-max centroid defuzzification when adjacent clipped trapezoids overlap and shift the center of area slightly near saturation boundaries. Reporting it transparently is scientifically rigorous and motivates exploring Takagi-Sugeno consequents in future work.

9. **Q: Why did you run two NASA POWER seasons (Summer vs. Kharif)?**
   **A:** In Greater Noida during Kharif monsoon 2024, rainfall ($760.09\,\text{mm}$) exceeded maize $ET_c$ ($366.17\,\text{mm}$), so neither FAO-56 nor FIS triggered irrigation (100% agreement). Adding the dry Summer season (Feb–Jun 2024: $29.12\,\text{mm}$ rain vs. $677.27\,\text{mm}$ $ET_c$) tested active deficit scheduling ($r = 0.7738$ between urgency and depletion).

10. **Q: Does SmartAgri AI prove water savings or yield improvement?**
    **A:** No. As stated clearly in both the UI and IEEE paper, no controlled field-plot trial was conducted. The system is a verified advisory software prototype—not an automated pump controller—and avoids unsubstantiated agronomic benefit claims.
