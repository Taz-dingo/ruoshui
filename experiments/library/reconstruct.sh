#!/bin/bash
# COLMAP 4.0 CPU pilot. Use a fresh directory prepared by select_views.py.
set -eu
cd "$1"
test -d images && test ! -e database.db || { echo 'Expected fresh run with images/' >&2; exit 1; }
mkdir sparse model
colmap feature_extractor --database_path database.db --image_path images \
    --ImageReader.single_camera 1 --ImageReader.camera_model SIMPLE_RADIAL \
    --ImageReader.camera_params 888,640,480,0 --FeatureExtraction.use_gpu 0 \
    --FeatureExtraction.num_threads 6 --SiftExtraction.max_num_features 3600
colmap exhaustive_matcher --database_path database.db --FeatureMatching.use_gpu 0 \
    --FeatureMatching.num_threads 6
colmap mapper --database_path database.db --image_path images --output_path sparse \
    --Mapper.num_threads 6 --Mapper.multiple_models 0
colmap model_converter --input_path sparse/0 --output_path model --output_type TXT
colmap model_analyzer --path sparse/0
