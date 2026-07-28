from osgeo import gdal
import numpy as np

class GeoTiffWriter:
    def __init__(self):

        self.dataset = None

        self.width = 0
        self.height = 0
        self.bands = 1

        self.geoTransform = None
        self.projection = ""

        self.noDataValue = -9999.0

    def create(self,
               filename,
               width,
               height,
               bands=1,
               dtype=gdal.GDT_Float32):

        self.width = width
        self.height = height
        self.bands = bands

        driver = gdal.GetDriverByName("GTiff")
        self.dataset = driver.Create(filename,width,height,bands,dtype,
            options=[
                "COMPRESS=LZW",
                "TILED=YES",
                "BIGTIFF=YES"
            ]
        )
        if self.dataset is None:
            raise RuntimeError(
                "Cannot create output GeoTIFF"
            )

    def set_projection(self, projection):

        self.projection = projection

        self.dataset.SetProjection(
            projection
        )

    def set_geo_transform(self, transform):

        self.geoTransform = transform

        self.dataset.SetGeoTransform(
            transform
        )

    def set_nodata(self,
                   value=-9999.0):
        self.noDataValue = value
        for i in range(self.bands):

            band = self.dataset.GetRasterBand(i+1)
            band.SetNoDataValue(value)

    def write_block(self,
                    data,
                    band=1,
                    xoff=0,
                    yoff=0):

        if data.dtype != np.float32:

            data = data.astype(
                np.float32
            )
        raster_band = self.dataset.GetRasterBand(
            band
        )
        raster_band.WriteArray(
            data,
            xoff,
            yoff

        )
        raster_band.FlushCache()

    def write_full(self,
                   data,
                   band=1):
        if data.dtype != np.float32:

            data = data.astype(
                np.float32
            )
        raster_band = self.dataset.GetRasterBand(
            band
        )
        raster_band.WriteArray(
            data
        )
        raster_band.FlushCache()

    def close(self):

        if self.dataset:

            self.dataset.FlushCache()

            self.dataset = None