import numpy as np


def pixel_to_coordinate(geo_transform, px, py):
    """
    Convert pixel position to map coordinates.
    """
    x = geo_transform[0] + px * geo_transform[1] + py * geo_transform[2]
    y = geo_transform[3] + px * geo_transform[4] + py * geo_transform[5]

    return x, y


def coordinate_to_pixel(geo_transform, x, y):
    """
    Convert map coordinates to pixel position.
    """
    px = int((x - geo_transform[0]) / geo_transform[1])
    py = int((y - geo_transform[3]) / geo_transform[5])

    return px, py


def calculate_bounds(reader):

    gt = reader.geoTransform

    width = reader.imageWidth
    height = reader.imageHeight


    corners = [
        (0,0),
        (width-1,0),
        (0,height-1),
        (width-1,height-1)
    ]


    xs=[]
    ys=[]


    for px,py in corners:


        x = (
            gt[0]
            +
            px * gt[1]
            +
            py * gt[2]
        )


        y = (
            gt[3]
            +
            px * gt[4]
            +
            py * gt[5]
        )


        lon,lat = reader.transformer.transform(
            x,
            y
        )


        xs.append(lon)
        ys.append(lat)

    return (
        min(xs),
        min(ys),
        max(xs),
        max(ys)
    )

def check_overlap(bounds1, bounds2):
    """
    Check whether two raster bounds overlap.

    bounds:
        xmin, ymin, xmax, ymax
    """

    xmin1, ymin1, xmax1, ymax1 = bounds1
    xmin2, ymin2, xmax2, ymax2 = bounds2

    if xmax1 <= xmin2 or xmax2 <= xmin1:
        return False

    if ymax1 <= ymin2 or ymax2 <= ymin1:
        return False

    return True


def get_overlap_bounds(bounds1, bounds2):
    """
    Get overlapping area between two rasters.
    """

    xmin1, ymin1, xmax1, ymax1 = bounds1
    xmin2, ymin2, xmax2, ymax2 = bounds2

    xmin = max(xmin1, xmin2)
    ymin = max(ymin1, ymin2)
    xmax = min(xmax1, xmax2)
    ymax = min(ymax1, ymax2)

    if xmin >= xmax or ymin >= ymax:
        return None

    return xmin, ymin, xmax, ymax


def align_coordinate(value, resolution):
    """
    Align coordinate to raster grid.
    """

    return round(value / resolution) * resolution


def create_empty_array(width, height, nodata=-9999.0):
    """
    Create empty float raster array.
    """

    return np.full(
        (height, width),
        nodata,
        dtype=np.float32
    )


def update_max_pixel(destination, source, nodata=-9999.0):
    """
    Update destination using maximum pixel value.

    Equivalent to Java MosaicMaxFloat:
        output = max(input, output)
    """

    valid_pixels = source != nodata

    destination[valid_pixels] = np.maximum(
        destination[valid_pixels],
        source[valid_pixels]
    )

    return destination


def memory_size(array):
    """
    Return numpy array memory usage in MB.
    """

    return array.nbytes / (1024 * 1024)


def world_to_mosaic_pixel(
        x,
        y,
        xmin,
        ymax,
        resolution
):

    col = int(
        (x - xmin)
        /
        resolution
    )

    row = int(
        (ymax - y)
        /
        resolution
    )

    return row, col