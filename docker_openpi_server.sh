#!/bin/bash

docker run -it -d \
  --name openpi_server_libero \
  --network host \
  --init \
  --gpus all \
  -e CUDA_VISIBLE_DEVICES=6,7 \
  --mount type=bind,source=/dev/shm,target=/dev/shm \
  -v $PWD:/app \
  -v ${OPENPI_DATA_HOME:-$HOME/.cache/openpi}:/openpi_assets \
  -e SERVER_ARGS \
  -e OPENPI_DATA_HOME=/openpi_assets \
  -e IS_DOCKER=true \
  -e http_proxy \
  -e https_proxy \
  -e all_proxy \
  --env="QT_X11_NO_MITSHM=1" \
  -v /tmp/.X11-unix:/tmp/.X11-unix:rw  \
  -v /home/lidongquan/.Xauthority:/root/.Xauthority \
  -e VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/nvidia_icd.json \
  -v /usr/share/vulkan/icd.d/nvidia_icd.json:/usr/share/vulkan/icd.d/nvidia_icd.json \
  openpi_server:latest \
  /bin/bash
  #要想运行Dockerfile已有的CMD 必须去掉/bin/bash 