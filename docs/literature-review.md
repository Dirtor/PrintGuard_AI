# PrintGuard AI Literature Review

This note lists papers that are directly relevant to PrintGuard AI's current research direction: file-based FDM printability and failure-risk prediction using STL geometry, G-code/toolpath features, and slicer/material parameters. Webcam monitoring papers are kept as future-work references, not as the MVP foundation.

## Recommended Reading Order

### 1. Core Reviews

1. Oleff, A., Kuster, B., Stonis, M., & Overmeyer, L. (2021). *Process monitoring for material extrusion additive manufacturing: a state-of-the-art review*. Progress in Additive Manufacturing, 6, 705-730. https://doi.org/10.1007/s40964-021-00192-4
   - Use for: defining the research field, in-situ monitoring taxonomy, sensor categories, research gaps.
   - Relevance: strongest general reference for material-extrusion/FDM monitoring.

2. Fu, Y., Downey, A., Yuan, L., Pratt, A., & Balogun, Y. (2021). *In situ monitoring for fused filament fabrication process: A review*. Additive Manufacturing, 38, 101749. https://doi.org/10.1016/j.addma.2020.101749
   - Use for: webcam/sensor monitoring background and literature map.
   - Relevance: supports the webcam monitoring part of PrintGuard AI.

3. Razvi, S. A., Feng, S. C., Narayanan, A. N., Lee, Y.-T., & Witherell, P. (2019). *A review of machine learning applications in additive manufacturing*. ASME IDETC-CIE 2019. https://www.nist.gov/publications/review-machine-learning-applications-additive-manufacturing
   - Use for: positioning PrintGuard AI as an ML-for-AM quality and decision-support system.
   - Relevance: supports using ML to convert AM process data into predictive recommendations.

4. Aktepe, E., & Ergun, U. (2025). *Machine Learning Approaches for FDM-Based 3D Printing: A Literature Review*. Applied Sciences, 15(18), 10001. https://doi.org/10.3390/app151810001
   - Use for: current overview of FDM-specific ML models, including parameter tables and image streams.
   - Relevance: useful for choosing baseline models by data modality.

## File-Based Printability and Geometry Risk

5. Budinoff, H. D., & McMains, S. (2021). *Will it print: a manufacturability toolbox for 3D printing*. International Journal on Interactive Design and Manufacturing, 15, 613-630. https://doi.org/10.1007/s12008-021-00786-w
   - Use for: model-upload printability analysis, geometric manufacturability checks, thin feature and support-related reasoning.
   - Relevance: closest literature match for the product direction of "upload a model and assess print risk."

6. Jignasu, A., Marshall, K. O., Mishra, A. K., Rillo, L. N., Ganapathysubramanian, B., Balu, A., Hegde, C., & Krishnamurthy, A. (2024). *Slice-100K: A Multimodal Dataset for Extrusion-based 3D Printing*. arXiv:2407.04180. https://arxiv.org/abs/2407.04180
   - Use for: dataset design linking tessellated CAD models, G-code files, geometry properties, and renderings.
   - Relevance: closest dataset reference for STL/G-code learning.

7. Ntousia, M., Fudos, I., Moschopoulos, S., & Stamati, V. (2023). *Predicting Geometric Errors and Failures in Additive Manufacturing*. Rapid Prototyping Journal, 29(9), 1843-1861. https://doi.org/10.1108/RPJ-11-2022-0402
   - Use for: geometric risk framing, including thin parts, overhang collapse, and support-related failure.
   - Relevance: supports STL geometry analysis and risk maps.

8. Patil, S., Deshpande, Y., & Parle, D. (2024). *Comparative Analysis of 3D Printing Support Structure Prediction Using Feature Selection Methods for Classification Algorithms*. International Journal of Intelligent Systems and Applications in Engineering, 12(3), 71-81. https://www.ijisae.org/index.php/IJISAE/article/view/5224
   - Use for: support-needed classification using CAD/process features.
   - Relevance: useful for PrintGuard AI's support-collapse and support-risk module.

9. Zhou, Q.-Y., Park, J., & Koltun, V. (2018). *Open3D: A Modern Library for 3D Data Processing*. arXiv:1801.09847. https://arxiv.org/abs/1801.09847
   - Use for: 3D data processing foundation, mesh/point-cloud handling, normals, and geometry workflows.
   - Relevance: supports later advanced geometry analysis; trimesh may still be simpler for the first MVP feature extractor.

## Future Work: Failure Detection and Vision Monitoring

10. Zhang, Z., Fidan, I., & Allen, M. (2020). *Detection of Material Extrusion In-Process Failures via Deep Learning*. Inventions, 5(3), 25. https://doi.org/10.3390/inventions5030025
   - Use for: CNN-based failure detection, failure categories, PLA experiment framing.
   - Relevance: directly maps to first-layer failure, layer shifting, warping, and in-process failure labels.

11. Jin, Z., Zhang, Z., & Gu, G. X. (2019). *Autonomous in-situ correction of fused deposition modeling printers using computer vision and deep learning*. Manufacturing Letters, 22, 11-15. https://doi.org/10.1016/j.mfglet.2019.09.005
   - Use for: camera-based feedback loop and automatic correction concept.
   - Relevance: good future-phase reference; MVP should predict and recommend before controlling the printer.

12. Brion, D. A. J., & Pattinson, S. W. (2022). *Generalisable 3D printing error detection and correction via multi-head neural networks*. Nature Communications, 13, 4654. https://doi.org/10.1038/s41467-022-31985-y
   - Use for: generalized image-based detection across parts, materials, printers, and toolpaths.
   - Relevance: strong reference for why multi-geometry datasets matter.

13. Chen, Z., Santhakumar, P., Granland, K., Troeung, C., Chen, C., & Tang, Y. (2023). *Predicting future warping from the first layer: A vision-based deep learning method for 3D printing monitoring*. IEEE CASE 2023. https://doi.org/10.1109/CASE56687.2023.10260603
   - Use for: predictive framing instead of post-failure detection.
   - Relevance: very close to PrintGuard AI's "predict before catastrophic failure" claim.

14. Petsiuk, A. L., & Pearce, J. M. (2020). *Open source computer vision-based layer-wise 3D printing analysis*. Additive Manufacturing, 36, 101473. https://doi.org/10.1016/j.addma.2020.101473
   - Use for: open-source layer-wise image analysis and error tracking.
   - Relevance: useful for a later low-cost webcam risk-update module.

15. Petsiuk, A., & Pearce, J. M. (2022). *Towards Smart Monitored AM: Open Source In-Situ Layer-wise 3D Printing Image Anomaly Detection Using Histograms of Oriented Gradients and a Physics-Based Rendering Engine*. Additive Manufacturing, 52, 102690. https://doi.org/10.1016/j.addma.2022.102690
    - Use for: comparing real layer images against G-code-rendered ideal references.
    - Relevance: strong bridge between G-code and webcam modalities.

16. Werkle, K. T., Trage, C., Wolf, J., & Mohring, H.-C. (2024). *Generalizable process monitoring for FFF 3D printing with machine vision*. Production Engineering, 18, 593-601. https://doi.org/10.1007/s11740-023-01234-2
    - Use for: layer-by-layer comparison between actual contour and G-code-derived target contour.
    - Relevance: another strong bridge between G-code and vision monitoring.

## Multi-Modal and Sensor Fusion

17. Khusheef, A. S., Shahbazi, M., & Hashemi, R. (2024). *Deep Learning-Based Multi-Sensor Fusion for Process Monitoring: Application to Fused Deposition Modeling*. Arabian Journal for Science and Engineering, 49, 10501-10522. https://doi.org/10.1007/s13369-023-08340-4
    - Use for: data-level, feature-level, and decision-level fusion design.
    - Relevance: supports future fusion between file-based prediction and live monitoring.

## Explainability and Baseline Models

18. Chen, T., & Guestrin, C. (2016). *XGBoost: A Scalable Tree Boosting System*. KDD 2016. https://doi.org/10.1145/2939672.2939785
    - Use for: structured-feature baseline model.
    - Relevance: good first model for geometry + slicer + G-code tabular features.

19. Lundberg, S. M., & Lee, S.-I. (2017). *A Unified Approach to Interpreting Model Predictions*. NeurIPS 2017. https://arxiv.org/abs/1705.07874
    - Use for: SHAP explanations.
    - Relevance: useful for converting high-risk predictions into feature-level reasons.

20. Linardatos, P., Papastefanopoulos, V., & Kotsiantis, S. (2021). *Explainable AI: A Review of Machine Learning Interpretability Methods*. Entropy, 23(1), 18. https://doi.org/10.3390/e23010018
    - Use for: explainable AI background.
    - Relevance: supports the project's "failure reasons and recommendations" section.

## How This Maps to PrintGuard AI

| Project module | Best literature support |
| --- | --- |
| STL geometry analyzer | Budinoff & McMains 2021; Ntousia et al. 2023; Zhou et al. 2018 |
| G-code feature extractor | Slice-100K; Petsiuk & Pearce 2022; Werkle et al. 2024 |
| Slicer/process parameters | Razvi et al. 2019; Aktepe & Ergun 2025; XGBoost |
| Webcam risk update | Zhang et al. 2020; Brion & Pattinson 2022; Chen et al. 2023 |
| Multi-modal fusion future work | Khusheef et al. 2024; Slice-100K |
| Explanations/recommendations | SHAP; Linardatos et al. 2021 |

## Suggested Research Claim

PrintGuard AI can be positioned as a research-oriented, file-first printability and failure-risk prediction system for FDM printing. The key distinction is that it does not try to replace mature webcam failure detectors; it estimates risk from the model, toolpath, and slicer settings before printing, then explains likely causes and recommends changes. Webcam evidence can later update the original risk estimate during printing.
