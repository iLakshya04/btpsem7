"""S21 explorer for the square unit cell. Run with: streamlit run streamlit_app.py"""
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.ensemble import ExtraTreesRegressor

DATA = Path(__file__).resolve().parent / 'consolidated_s21_data.csv'
SWEEPS = {
    'Change x (h = 0.5 µm)': {'name': 'x', 'other': 'h', 'fixed': 0.5, 'default': 32},
    'Change h (x = 63 µm)': {'name': 'h', 'other': 'x', 'fixed': 63.0, 'default': 12},
}


@st.cache_data
def load_data():
    df = pd.read_csv(DATA)
    df.columns = ['x', 'h', 'f', 'mag', 'phase']
    return df


def sweep_data(sweep):
    df = load_data()
    rows = df[df[sweep['other']] == sweep['fixed']]
    # The h sweep starts at 2 um; the single h = 0.5 shape at x = 63 belongs to the x sweep
    if sweep['name'] == 'h':
        rows = rows[rows.h >= 2]
    return rows


@st.cache_resource(max_entries=2, show_spinner='Training the model...')
def train(label, hidden_size):
    """Fit on one sweep, leaving out `hidden_size` if it was simulated."""
    sweep = SWEEPS[label]
    rows = sweep_data(sweep)
    rows = rows[rows[sweep['name']] != hidden_size]
    angle = np.radians(rows.phase)
    targets = np.column_stack([rows.mag, np.sin(angle), np.cos(angle)])
    # 30 trees keeps memory small enough for free hosting
    model = ExtraTreesRegressor(n_estimators=30, random_state=42, n_jobs=-1)
    return model.fit(rows[[sweep['name'], 'f']].to_numpy(), targets)


st.set_page_config(page_title='THz unit cell S21', layout='wide')
st.title('S21 of a square unit cell, 0.1 to 4 THz')

label = st.radio('Which dimension to change', list(SWEEPS), horizontal=True)
sweep = SWEEPS[label]
name = sweep['name']
data = sweep_data(sweep)
low, high = int(data[name].min()), int(data[name].max())
size = st.slider(f'{name} (µm)', low, high, sweep['default'], 1, key=label)

simulated = data[data[name] == size].sort_values('f')
frequencies = np.sort(data.f.unique())
model = train(label, size if len(simulated) else None)
pred = model.predict(np.column_stack([np.full(len(frequencies), size), frequencies]))
pred_mag = pred[:, 0]
pred_phase = np.degrees(np.arctan2(pred[:, 1], pred[:, 2]))

curves = pd.DataFrame({'f': frequencies, 'mag': pred_mag, 'phase': pred_phase, 'source': 'Predicted'})
if len(simulated):
    curves = pd.concat([curves, simulated[['f', 'mag', 'phase']].assign(source='Simulated')])
    st.info('This size was simulated. It was hidden from the model during training, '
            'so the two curves show how well it predicts a size it has not seen.')
    if size in (low, high):
        st.warning('This is the end of the range, so hiding it forces the model to '
                   'extrapolate. Expect a larger error.')
else:
    st.info('This size was not simulated. Only the prediction is shown; check it '
            'against a simulation before relying on it.')

columns = st.columns(4)
has_dip = pred_mag.min() < -3  # a shallower minimum is not a meaningful resonance
columns[0].metric('Predicted dip frequency',
                  f'{frequencies[pred_mag.argmin()]:.3f} THz' if has_dip else 'No clear dip')
if has_dip and len(simulated):
    columns[0].caption(f'Simulated: {simulated.f.iloc[simulated.mag.to_numpy().argmin()]:.3f} THz')
columns[1].metric('Predicted lowest |S21|', f'{pred_mag.min():.2f} dB')
if len(simulated):
    phase_error = np.abs((pred_phase - simulated.phase.to_numpy() + 180) % 360 - 180).mean()
    columns[2].metric('Magnitude error (mean)',
                      f'{np.abs(pred_mag - simulated.mag.to_numpy()).mean():.2f} dB')
    columns[3].metric('Phase error (mean)', f'{phase_error:.1f}°')

base = alt.Chart(curves).encode(
    x=alt.X('f:Q', title='Frequency (THz)'),
    color=alt.Color('source:N', title=None, legend=alt.Legend(orient='top')),
)
st.subheader('Transmission magnitude')
st.altair_chart(base.mark_line().encode(y=alt.Y('mag:Q', title='|S21| (dB)')),
                use_container_width=True)
st.subheader('Transmission phase')
st.altair_chart(base.mark_circle(size=8).encode(y=alt.Y('phase:Q', title='Phase (degrees)')),
                use_container_width=True)

st.download_button('Download this prediction (CSV)',
                   pd.DataFrame({'frequency_THz': frequencies, 'S21_mag_dB': pred_mag,
                                 'S21_phase_deg': pred_phase}).to_csv(index=False),
                   file_name=f's21_{name}{size}.csv', mime='text/csv')
st.caption('Extra trees model trained on simulation data. Straight-line interpolation between '
           'simulated sizes is about as accurate on this data; see the notebook.')
