# Original JPEG laboratory

Tested with CPython3.11.15 and Pillow13.0.0. Install with `python3 -m pip install -r requirements.txt`, then run `python3 jpeg_lab.py`. This writes original generated fixtures under output/ and proof-results.json. No external photographs, fonts, account or network are used by the experiment. Pixel errors, file sizes and codec versions are fixture-specific. The separate 8×8 uniform-quantization model is not a JPEG encoder or real encoder coefficient trace. Quality is encoder-specific; quality100 is not a lossless guarantee.
