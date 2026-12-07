# Dataset source and attribution

**Dataset:** EduRABSA (Education Review Aspect-Based Sentiment Analysis), ASTE task dataset  
**Repository:** https://huggingface.co/datasets/yhua219/EduRABSA_ASTE  
**Research paper:** https://arxiv.org/abs/2508.17008  
**Dataset release:** https://zenodo.org/records/18500196  
**Licence:** Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0), as stated by the dataset release.

The dataset card describes a manually annotated collection of public tertiary student reviews. The wider EduRABSA collection contains 6,500 sampled reviews across course, teacher and university review types; this project loads the ASTE task-specific repository and uses the aspect/opinion/sentiment annotations provided in its `output` field. The exact number of usable records is printed and saved by `train_model.py` after download; do not assume that the ASTE subset contains all 6,500 records.

**Important scope note:** These are public tertiary-education reviews, not feedback collected from the user's own institution. Do not describe the records as campus-specific or as an original institutional survey. The application uses them as an education-feedback research dataset and demonstrates how the workflow can later be retrained on an institution's consented, anonymised feedback.

**Processing:** The training script retains records with at least one valid Positive/Neutral/Negative annotation. It creates one review-level target by majority vote across the review's aspect sentiment annotations, and also preserves the original aspect/opinion/sentiment rows for aspect-level summaries. Ties are resolved by the first label encountered in the annotations. A stratified 80/20 hold-out split is used for the review-level sentiment classifier.
