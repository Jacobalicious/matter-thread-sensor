FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libxrender1 libx11-6 libxext6 libxcursor1 libxft2 libxinerama1 libosmesa6 libegl1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir cadquery trimesh
RUN pip install --no-cache-dir matplotlib
