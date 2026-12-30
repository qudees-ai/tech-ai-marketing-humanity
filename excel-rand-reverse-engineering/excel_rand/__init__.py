"""Reverse-engineered model of Excel's RAND, RANDBETWEEN and RANDARRAY."""
from .model import (MT19937, excel_rand, excel_randarray, excel_randarray_value, excel_randbetween,
                    rand_from_draw, randarray_from_draw, randarray_rejects)
