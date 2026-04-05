# Computer Vision Formats

## COCO

Common Objects in Context format.

**File extension:** `.json`

**Structure:**
```json
{
  "images": [...],
  "annotations": [...],
  "categories": [...]
}
```

## YOLO

YOLO detection format (bounding box normalized to [0, 1]).

**File extension:** `.txt` (per image)

**Structure:**
```
class_id x_center y_center width height
```

## VOC

Pascal VOC XML format.

**File extension:** `.xml`

## CVAT

CVAT XML annotation format.

**File extension:** `.xml`

## ImageFolder

Folder structure where subdirectories are class names.

```
dataset/
  class1/
    img1.jpg
    img2.jpg
  class2/
    img3.jpg
```

## XML

Generic XML format for annotations.