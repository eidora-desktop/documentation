---
library_name: onnx
pipeline_tag: feature-extraction
tags:
- eidora
- eidora-model-zoo
- onnx
- onnxruntime
- embeddings
- image
---

# ResNet-50 IN1k — Image Embeddings

**Images · Residual CNN · Visual comparison baseline**

ResNet-50 is a widely used convolutional network built with residual connections. This EIDORA package exposes a 2,048-dimensional image representation rather than class scores.

- **Useful for:** Exploring broad visual groupings and comparing them with AlexNet, DINO, or CLIP.
- **Example data:** Collection photographs, object images, and digitized illustrations.
- **Main limitation:** The model was trained for ImageNet categories and can overlook small but important details in specialist collections.
- **Input size:** Each image is prepared at 224 × 224 pixels.

## Prepare your data

- **Provide image files.** Use JPEG (`.jpg`, `.jpeg`), PNG, BMP, GIF, TIFF (`.tif`, `.tiff`), or WebP, with one image for each item you want to compare. Add the files, a folder, or a ZIP archive as a Media Source, then select that source when running the model. Convert PDF pages or other unsupported document formats to individual images beforehand.
- **Select the frame or page.** EIDORA reads only the first frame of an animated image and the first page of a multipage image, including GIF and TIFF files. Export other frames or pages as separate image files when they should be represented.
- **Let EIDORA prepare the images.** EIDORA applies stored image orientation, converts to RGB, and places transparent pixels over a black background with the published defaults. It rescales and normalizes pixel values before creating the ONNX input; no manual resizing or normalization is required.
- **Check the model crop or resize.** The published default resizes the shorter edge to 232 pixels, then takes a 224 × 224 center crop. Check that the part you want to compare remains inside that crop. Exposed preparation controls are available under Advanced settings & parameters; changing them can change the embeddings.
- **Check image quality.** Borders, backgrounds, damage, and reproduction quality may affect similarities. Crop individual details beforehand when those details should be separate items.

Inspect the original images to assess what apparent similarities mean. Groups in a projection do not automatically establish a shared subject, authorship, date, or provenance.

## Technical details

| Property | Value |
| --- | --- |
| Modality | Image |
| Embedding | One 2,048-dimensional vector per image |
| Architecture | Convolutional network with residual connections |
| Input size | 224 × 224 pixels |
| Preparation | Resize shorter edge to 232; center crop to 224 × 224; bilinear interpolation; NCHW; truncate resize rounding |
| Pixel normalization | Rescale by 0.00392156862745098; mean `[0.485, 0.456, 0.406]`; standard deviation `[0.229, 0.224, 0.225]` |
| Pooling | global_average_pool |
| Normalization and comparison | L2 normalization; cosine similarity |
| Runtime format | ONNX, opset 17 |
| Input tensors | `pixel_values`; float32, `[batch, 3, 224, 224]` |
| Output tensor | `embedding`; float32, `[batch, 2048]` |
| Package version | 0.2.0 |
| Minimum EIDORA version | 0.1.0 |
| Declared execution providers | CUDA, CoreML, CPU |
| Adjustable preparation controls | Resize mode, Interpolation, Crop position, Short-edge size, Transparency background; original defaults preserved. |

Declared providers depend on the installed runtime, operating system, and hardware; this list does not establish that each provider has been tested.

## Source and citation

- **Upstream checkpoint:** [`torchvision/resnet50-imagenet1k-v2`](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet50.html).
- **Exact weights:** `IMAGENET1K_V2`.

**Training data:** ImageNet-1K, for supervised classification of images into 1,000 categories. The exact weights are `ResNet50_Weights.IMAGENET1K_V2`, trained with TorchVision's improved recipe; training details for the older V1 weights do not describe this artifact. See the [official V2 weight documentation and linked recipe](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet50.html).

EIDORA packages these pretrained features without a newly trained classification head.

ResNet-50 uses residual connections through a deep convolutional feature extractor. EIDORA takes the global-average-pooled features before the classification layer and L2-normalizes 2,048 values.

**License:** The EIDORA configuration uses `license: other`. TorchVision source software is BSD-3-Clause, but the supplied checkpoint information does not establish a blanket pretrained-weight license. Check upstream and applicable data terms before reuse or redistribution.

- **Reference:** [Deep Residual Learning for Image Recognition](https://arxiv.org/abs/1512.03385)
- **Source checkpoint:** [torchvision/resnet50-imagenet1k-v2](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet50.html)
- **Pretrained weights:** [IMAGENET1K_V2](https://download.pytorch.org/models/resnet50-11ad3fa6.pth)

**BibTeX:**

```bibtex
@inproceedings{he2016deep,
  title={Deep Residual Learning for Image Recognition},
  author={He, Kaiming and Zhang, Xiangyu and Ren, Shaoqing and Sun, Jian},
  booktitle={CVPR},
  year={2016}
}
```

Package settings are recorded in the published [configuration](https://huggingface.co/EIDORA/ResNet50_IN1k/blob/main/config.yaml). See the [EIDORA website](https://www.eidora.org/) for application guidance.
