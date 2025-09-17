import numpy as np
from datetime import datetime
import plotly.graph_objs as go
from dash import Dash, dcc, html, Input, Output

# --- Données marées ---
marees = [
    ("20/08 17:48", 3.02),
    ("21/08 00:12", 1.04),
    ("21/08 06:22", 2.96),
    ("21/08 12:32", 1.07),
    ("21/08 18:40", 3.18),
    ("22/08 01:05", 0.88),
    ("22/08 07:09", 3.08),
    ("22/08 13:21", 0.89),
    ("22/08 19:25", 3.31),
    ("23/08 01:50", 0.74),
    ("23/08 07:49", 3.17),
    ("23/08 14:03", 0.75),
    ("23/08 20:05", 3.41),
]

marees = [(datetime.strptime(t, "%d/%m %H:%M"), h) for t, h in marees]

# --- Fonction pour générer la courbe ---
def generate_marree(elevation=2.0, marge=0):
    seuil = elevation + marge
    times, hauteurs = [], []
    for i in range(len(marees)-1):
        t_start, h_start = marees[i]
        t_end, h_end = marees[i+1]
        t_segment = np.linspace(0, 1, 50)
        h_segment = (h_end - h_start) * np.sin(np.pi * t_segment - np.pi/2)/2 + (h_start + h_end)/2
        t_datetimes = [t_start + (t_end - t_start) * x for x in t_segment]
        times.extend(t_datetimes)
        hauteurs.extend(h_segment)
    return np.array(times), np.array(hauteurs), seuil

# --- Dash App ---
app = Dash(__name__)

app.layout = html.Div([
    html.H2("Marées interactives", style={'textAlign': 'center'}),
    
    # Sliders au-dessus du graphique
    html.Div([
        html.Label("Élévation (m)"),
        dcc.Slider(id='elevation-slider', min=0, max=5, step=0.1, value=1.5,
                   marks={i: str(i) for i in range(6)}, tooltip={"placement": "bottom", "always_visible": True}),
        html.Label("Marge (m)"),
        dcc.Slider(id='marge-slider', min=-1, max=1, step=0.05, value=0,
                   marks={i/10: str(i/10) for i in range(-10,11,2)}, tooltip={"placement": "bottom", "always_visible": True}),
    ], style={'width':'100%', 'padding':'20px'}),
    
    # Graphique
    dcc.Graph(id='marree-graph', style={'height':'600px'}),
    
    # Liste des zones jaunes
    html.Div(id='zones-list', style={'padding':'20px', 'fontSize':'14px'})
])

@app.callback(
    Output('marree-graph', 'figure'),
    Output('zones-list', 'children'),
    Input('elevation-slider', 'value'),
    Input('marge-slider', 'value')
)
def update_graph(elevation, marge):
    times, hauteurs, seuil = generate_marree(elevation, marge)
    fig = go.Figure()
    
    # Courbe de marée
    fig.add_trace(go.Scatter(x=times, y=hauteurs, mode='lines', name='Marée', line=dict(color='blue')))
    
    # Lignes horizontales
    fig.add_hline(y=elevation, line_dash="dash", line_color="green", annotation_text=f"Élévation ({elevation} m)")
    fig.add_hline(y=seuil, line_dash="dash", line_color="red", annotation_text=f"Seuil ({seuil} m)")
    
    # Zones jaunes et liste
    passage_mask = hauteurs < seuil
    in_zone = False
    zones_text = []
    for i in range(len(times)):
        if passage_mask[i] and not in_zone:
            in_zone = True
            zone_start = times[i]
        elif not passage_mask[i] and in_zone:
            in_zone = False
            zone_end = times[i-1]
            fig.add_vrect(x0=zone_start, x1=zone_end, fillcolor="yellow", opacity=0.3, line_width=0)
            zones_text.append(f"{zone_start.strftime('%d/%m %H:%M')} → {zone_end.strftime('%d/%m %H:%M')}")
    if in_zone:
        zone_end = times[-1]
        fig.add_vrect(x0=zone_start, x1=zone_end, fillcolor="yellow", opacity=0.3, line_width=0)
        zones_text.append(f"{zone_start.strftime('%d/%m %H:%M')} → {zone_end.strftime('%d/%m %H:%M')}")
    
    fig.update_layout(title="Marées et seuil de passage",
                      xaxis_title="Date & Heure",
                      yaxis_title="Hauteur (m)",
                      margin=dict(l=50, r=50, t=50, b=50))
    
    # Générer une liste HTML
    zones_html = [html.Div(f"Zone {i+1}: {txt}") for i, txt in enumerate(zones_text)]
    
    return fig, zones_html

if __name__ == '__main__':
    app.run(host="0.0.0.0")
