from osgeo import gdal, osr
import numpy as np
from pyproj import Transformer
class GeoTiffReader:
    def __init__(self):
        self.dataset = None
        self.imageWidth = 0
        self.imageHeight = 0
        self.noBands = 0
        self.geoTransform = None
        self.projection = ""
        self.xRes = 0.0
        self.yRes = 0.0
        self.ULX = 0.0
        self.ULY = 0.0
        self.URX = 0.0
        self.URY = 0.0
        self.LRX = 0.0
        self.LRY = 0.0
        self.LLX = 0.0
        self.LLY = 0.0
        self.datum = ""
        self.mapProjection = ""

        self.stdparallel = 0
        self.stdparallel2 = 0
        self.ORIGIN_LAT = 0
        self.ORIGIN_LON = 0
        self.FALSE_EASTING = 0
        self.FALSE_NORTHING = 0
        self.transformer = None

    def open(self, filename):
        self.dataset = gdal.Open(filename, gdal.GA_ReadOnly)
        if self.dataset is None:
            raise RuntimeError(f"Cannot open {filename}")

        self.imageWidth = self.dataset.RasterXSize
        self.imageHeight = self.dataset.RasterYSize
        self.noBands = self.dataset.RasterCount

        self.geoTransform = self.dataset.GetGeoTransform()

        self.projection = self.dataset.GetProjection()
        srs = osr.SpatialReference()
        srs.ImportFromWkt(
            self.projection
        )
        self.epsg = srs.GetAuthorityCode(None)
        if self.epsg:
            self.epsg = "EPSG:" + self.epsg
            
        srs = osr.SpatialReference()
        srs.ImportFromWkt(self.projection)

        epsg = srs.GetAuthorityCode(None)

        if epsg:

            self.transformer = Transformer.from_crs(
                f"EPSG:{epsg}",
                "EPSG:4326",
                always_xy=True
            )

        self.xRes = self.geoTransform[1]
        self.yRes = abs(self.geoTransform[5])

        self.ULX = self.geoTransform[0]
        self.ULY = self.geoTransform[3]

        self.URX = self.ULX + self.imageWidth * self.xRes
        self.URY = self.ULY

        self.LLX = self.ULX
        self.LLY = self.ULY - self.imageHeight * self.yRes

        self.LRX = self.URX
        self.LRY = self.LLY

        self.read_projection()

    def read_projection(self):
        srs = osr.SpatialReference()
        srs.ImportFromWkt(self.projection)
        self.datum = srs.GetAttrValue("DATUM")

        self.mapProjection = srs.GetAttrValue("PROJECTION")

        self.stdparallel = srs.GetProjParm(
            "standard_parallel_1",
            0.0)

        self.stdparallel2 = srs.GetProjParm(
            "standard_parallel_2",
            0.0)

        self.ORIGIN_LAT = srs.GetProjParm(
            "latitude_of_origin",
            0.0)

        self.ORIGIN_LON = srs.GetProjParm(
            "central_meridian",
            0.0)

        self.FALSE_EASTING = srs.GetProjParm(
            "false_easting",
            0.0)

        self.FALSE_NORTHING = srs.GetProjParm(
            "false_northing",
            0.0)

    def read_block(self,
                   band=1,
                   xoff=0,
                   yoff=0,
                   xsize=None,
                   ysize=None):
        if xsize is None:
            xsize = self.imageWidth
        if ysize is None:
            ysize = self.imageHeight
        raster_band = self.dataset.GetRasterBand(band)

        data = raster_band.ReadAsArray(
            xoff,
            yoff,
            xsize,
            ysize
        )
        return data.astype(np.float32)

    def close(self):
        self.dataset = None