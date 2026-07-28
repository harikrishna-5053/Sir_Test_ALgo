import math
import os
from osgeo import osr
from .geotiff_reader import GeoTiffReader
from .geotiff_writer import GeoTiffWriter
from .utils import (
    calculate_bounds,
    check_overlap,
    create_empty_array,
    update_max_pixel
)


class MosaicCPU:

    def __init__(self):

        self.input_files = []
        self.output_file = ""

        self.resolution = None
        self.bounds = None

        self.width = 0
        self.height = 0

        self.output_projection = None


    def add_files(self, files):

        self.input_files = files



    def set_output(self, filename):

        self.output_file = filename



    def calculate_mosaic_extent(self):

        xmin = float("inf")
        ymin = float("inf")

        xmax = float("-inf")
        ymax = float("-inf")

        # ---------------------------------------------
        # Store metadata of every tile
        # ---------------------------------------------
        tile_info = []


        for file in self.input_files:


            reader = GeoTiffReader()

            reader.open(file)


            bounds = calculate_bounds(reader)
            tile_info.append({

            "name": os.path.basename(file),

            "ulx": reader.ULX,
            "uly": reader.ULY,

            "lrx": reader.LRX,
            "lry": reader.LRY,

            "xmin": bounds[0],
            "ymin": bounds[1],
            "xmax": bounds[2],
            "ymax": bounds[3],

            "width": reader.imageWidth,
            "height": reader.imageHeight

        })


            xmin = min(
                xmin,
                bounds[0]
            )

            ymin = min(
                ymin,
                bounds[1]
            )

            xmax = max(
                xmax,
                bounds[2]
            )

            ymax = max(
                ymax,
                bounds[3]
            )


            if self.resolution is None:

                self.resolution = 0.00008983


            if self.output_projection is None:

                self.output_projection = reader.projection


            reader.close()



        self.bounds = (
            xmin,
            ymin,
            xmax,
            ymax
        )


        self.width = math.ceil(
            (xmax-xmin)
            /
            self.resolution
        )


        self.height = math.ceil(
            (ymax-ymin)
            /
            self.resolution
        )

        print("\n")
        print("=" * 60)
        print("OUTPUT CANVAS ESTIMATION")
        print("=" * 60)

        print(f"Canvas Xmin : {xmin}")
        print(f"Canvas Ymin : {ymin}")
        print(f"Canvas Xmax : {xmax}")
        print(f"Canvas Ymax : {ymax}")

        print()

        print(f"Canvas Width  : {self.width}")
        print(f"Canvas Height : {self.height}")
        print("\n")
        print("=" * 60)
        print("RELATIVE POSITION OF EACH TILE")
        print("=" * 60)

        max_end_col = 0
        max_end_row = 0

        for tile in tile_info:
            relative_x = tile["xmin"] - xmin
            relative_y = ymax - tile["ymax"]
            print(f"Relative X : {relative_x:.6f}")
            print(f"Relative Y : {relative_y:.6f}")
            start_col = round(
                relative_x
                /
                self.resolution
            )

            start_row = round(
                relative_y
                /
                self.resolution
            )

            end_col = math.ceil(
                (tile["xmax"] - xmin)
                /
                self.resolution
            )

            end_row = math.ceil(
                (ymax - tile["ymin"])
                /
                self.resolution
            )
            max_end_col = max(max_end_col,end_col)
            max_end_row = max(max_end_row,end_row)
            print("\n--------------------------------------")

            print(f"Tile : {tile['name']}")

            print(f"Start Column : {start_col}")
            print(f"Start Row    : {start_row}")

            print(f"End Column   : {end_col}")
            print(f"End Row      : {end_row}")
            print("\n")
        print("=" * 60)
        print("CANVAS VALIDATION")
        print("=" * 60)

        print(f"Maximum End Column : {max_end_col}")
        print(f"Canvas Width       : {self.width}")
        if max_end_col == self.width:
             print("X Validation : PASS")
        else:
             print("X Validation : FAIL")

        print()

        print(f"Maximum End Row : {max_end_row}")
        print(f"Canvas Height   : {self.height}")

        if max_end_row == self.height:
            print("Y Validation : PASS")
        else:
            print("Y Validation : FAIL")  




    def create_mosaic(self):


        print("Calculating mosaic extent...")


        self.calculate_mosaic_extent()


        print(
            f"Mosaic size: {self.width} x {self.height}"
        )



        mosaic = create_empty_array(
            self.width,
            self.height
        )


        xmin, ymin, xmax, ymax = self.bounds



        for file in self.input_files:


            print(
                "Processing:",
                os.path.basename(file)
            )


            reader = GeoTiffReader()

            reader.open(file)



            tile_bounds = calculate_bounds(reader)



            if not check_overlap(
                self.bounds,
                tile_bounds
            ):

                reader.close()

                continue



            block_size = 512



            for yoff in range(
                0,
                reader.imageHeight,
                block_size
            ):



                for xoff in range(
                    0,
                    reader.imageWidth,
                    block_size
                ):



                    xsize = min(
                        block_size,
                        reader.imageWidth-xoff
                    )


                    ysize = min(
                        block_size,
                        reader.imageHeight-yoff
                    )



                    data = reader.read_block(
                        xoff=xoff,
                        yoff=yoff,
                        xsize=xsize,
                        ysize=ysize
                    )



                    gt = reader.geoTransform



                    for y in range(
                        data.shape[0]
                    ):



                        for x in range(
                            data.shape[1]
                        ):



                            value = data[y,x]



                            if value == -9999:

                                continue

                            pixel_x = xoff + x
                            pixel_y = yoff + y


                            utm_x = (
                                gt[0]
                                +
                                pixel_x * gt[1]
                                +
                                gt[2] * pixel_y
                                +
                                gt[1] / 2
                            )

                            utm_y = (
                                gt[3]
                                +
                                gt[4] * pixel_x
                                +
                                gt[5] * pixel_y
                                +
                                gt[5] / 2
                            )

                            map_x, map_y = reader.transformer.transform(
                                utm_x,
                                utm_y
                            )

                            col = round((map_x - xmin) / self.resolution)
                            row = round((ymax - map_y) / self.resolution)

                          



                            if (
                                0 <= row < self.height
                                and
                                0 <= col < self.width
                            ):



                                if mosaic[row,col] == -9999:

                                    mosaic[row,col] = value


                                else:

                                    mosaic[row,col] = max(
                                        mosaic[row,col],
                                        value
                                    )



            reader.close()



        self.write_output(
            mosaic
        )



    def write_output(self, mosaic):


        xmin, ymin, xmax, ymax = self.bounds



        writer = GeoTiffWriter()



        writer.create(
            self.output_file,
            self.width,
            self.height
        )



        writer.set_geo_transform(
            (
                xmin,
                self.resolution,
                0,
                ymax,
                0,
                -self.resolution
            )
        )

        srs = osr.SpatialReference()
        srs.ImportFromEPSG(4326)

        writer.set_projection(
            srs.ExportToWkt()
        )



        writer.set_nodata(
            -9999
        )



        writer.write_full(
            mosaic
        )



        writer.close()



        print(
            "Mosaic created:",
            self.output_file
        )