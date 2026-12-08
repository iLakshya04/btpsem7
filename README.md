# S21 prediction for a square unit cell (0.1 to 4 THz)

**Live app: https://ilakshya04.github.io/btpsem7/**

It runs in your browser, so the first load can take a minute or two.

Predicting the transmission magnitude and phase (S21) of a square unit cell from simulation data.

## Project and team

UG project (EC 392), *Study and Modeling of Planar Structures for High Frequency (THz) Applications*, Department of Electronics Engineering, IIT (BHU) Varanasi.

- **Team:** Pratyush Mishra, Shivam Raj, Lakshya
- **Supervisor:** Dr. Somak Bhattacharyya

Lakshya later upgraded the work (December 2026): phase prediction, testing on sizes not used in training, comparison with interpolation, and the web app.

## Files

| File | Description |
|---|---|
| `btp_s21_models.ipynb` | **Current notebook.** Trains and compares models for magnitude and phase |
| `streamlit_app.py` | Web app: pick a size and see predicted magnitude and phase |
| `index.html` | Runs the web app in the browser for the live link |
| `requirements.txt` | Packages needed to run the web app on your own computer |
| `consolidated_s21_data.csv` | Merged simulation data, 51,051 rows |
| `data_processor.py` | Merges the four raw exports into the CSV (`python data_processor.py`) |
| `65_sqr_s21_*.txt` | Raw simulator exports: magnitude and phase for each sweep |
| `btpSem74.ipynb` | Earlier notebook: magnitude only, `x` sweep only. Kept for reference |

## Data

| Sweep | Varying | Fixed |
|---|---|---|
| `x` sweep | `x` from 2 to 64 µm (33 sizes) | `h` = 0.5 µm |
| `h` sweep | `h` from 2 to 36 µm (18 heights) | `x` = 63 µm |

Each shape has 1,001 frequency points from 0.1 to 4 THz. `x` and `h` never vary together, so predictions for other combinations are not supported.

## Web app

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

For a simulated size, the app hides that size during training and shows prediction against simulation. For other sizes it shows the prediction only. It trains one Extra trees model per sweep, so its errors differ a little from the notebook's table.

## Run the notebook

```bash
pip install numpy pandas matplotlib scikit-learn jupyter
jupyter notebook btp_s21_models.ipynb
```

The full run takes a few minutes. The Gradio demo at the end is off by default and needs `gradio`.

## Results on sizes not used in training

Whole sizes are held out in 5 folds. The smallest and largest value of each sweep stay in training.

| Method | Magnitude error (dB) | Phase error (degrees) |
|---|---|---|
| Linear regression | 2.09 | 48.6 |
| Random forest | 0.36 | 5.0 |
| Neural network | 0.14 | 1.24 |
| Extra trees | 0.16 | 1.10 |
| Straight-line interpolation (no ML) | 0.15 | 0.93 |

Errors are mean absolute errors.

- Machine learning does not yet beat straight-line interpolation on this data.
- A random row split gives much smaller errors, because neighbouring frequencies of the same shape appear in both training and test data. It overstates how well the model handles new sizes.
- Average errors hide shifts in resonance frequency. Check resonances against simulation before using a prediction in a design.

## Next step

Simulate a grid in which `x` and `h` vary together, then test again whether a learned model improves on interpolation.
