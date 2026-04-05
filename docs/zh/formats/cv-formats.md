# 计算机视觉格式

## COCO

Common Objects in Context 格式。

**文件扩展名：** `.json`

**结构：**
```json
{
  "images": [...],
  "annotations": [...],
  "categories": [...]
}
```

## YOLO

YOLO 检测格式（边界框归一化到 [0, 1]）。

**文件扩展名：** `.txt`（每张图像一个）

**结构：**
```
class_id x_center y_center width height
```

## VOC

Pascal VOC XML 格式。

**文件扩展名：** `.xml`

## CVAT

CVAT XML 标注格式。

**文件扩展名：** `.xml`

## ImageFolder

子目录名称作为类名的文件夹结构。

```
dataset/
  class1/
    img1.jpg
    img2.jpg
  class2/
    img3.jpg
```

## XML

通用 XML 标注格式。