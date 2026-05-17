"""
serveur.py
==========
Lance un serveur HTTP local sur http://localhost:5000
qui simule le comportement de l'ESP8266 + Serveur IoT.

Routes :
  GET /          → dashboard HTML complet
  GET /data      → JSON temps réel (1 mesure simulée)
  GET /historique → JSON des 60 dernières mesures
"""

from flask import Flask, jsonify, render_template_string
from simulateur import generer_mesure, PROFILS
import threading, time, collections, random

app = Flask(__name__)

# ─── Buffer circulaire des 60 dernières mesures ──────────────
historique = collections.deque(maxlen=60)
etat_courant = {}
scenario_actif = "normal"
compteur = 0

def boucle_simulation():
    """Thread qui génère une mesure toutes les 3s (simulées = 30s réelles)."""
    global etat_courant, scenario_actif, compteur
    while True:
        mesure = generer_mesure(scenario_actif, t=compteur)
        etat_courant = mesure
        historique.append(mesure)
        compteur += 1
        time.sleep(3)

# ─── Routes Flask ────────────────────────────────────────────
@app.route("/data")
def data():
    """Simule le GET http://192.168.1.10/data de l'ESP8266."""
    return jsonify(etat_courant)

@app.route("/historique")
def hist():
    return jsonify(list(historique))

@app.route("/scenario/<nom>")
def changer_scenario(nom):
    global scenario_actif, compteur
    if nom in PROFILS:
        scenario_actif = nom
        compteur = 0
        return jsonify({"ok": True, "scenario": nom,
                        "label": PROFILS[nom]["label"]})
    return jsonify({"erreur": "Scénario inconnu"}), 404

@app.route("/")
def dashboard():
    return render_template_string(DASHBOARD_HTML)

# ─── Template HTML du dashboard ─────────────────────────────
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>IoT — Supervision Qualité Air</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,Arial,sans-serif;background:#f4f6f8;color:#222}
header{background:#0F4878;color:#fff;padding:14px 24px;
       display:flex;align-items:center;justify-content:space-between}
header h1{font-size:17px;font-weight:500}
.status{font-size:12px;opacity:.8}
.dot{width:9px;height:9px;border-radius:50%;background:#1D9E75;
     display:inline-block;margin-right:5px;animation:blink 1.5s infinite}
@keyframes blink{0%,100%{opacity:1}50%{opacity:.3}}
main{padding:20px;max-width:1100px;margin:0 auto}
.sc-bar{display:flex;gap:8px;margin-bottom:18px;flex-wrap:wrap}
.sc-btn{padding:6px 16px;border-radius:20px;font-size:12px;font-weight:500;
        border:1.5px solid #ccc;background:#fff;cursor:pointer;transition:.2s}
.sc-btn:hover{border-color:#0F4878;color:#0F4878}
.sc-btn.active{background:#0F4878;color:#fff;border-color:#0F4878}
.aqi-banner{text-align:center;padding:16px;border-radius:10px;
            margin-bottom:18px;font-size:15px;font-weight:500;
            transition:background .4s,color .4s}
.grid4{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:18px}
@media(max-width:700px){.grid4{grid-template-columns:1fr 1fr}}
.card{background:#fff;border-radius:10px;padding:14px;
      border:1px solid #e2e8f0}
.card-label{font-size:11px;color:#666;margin-bottom:4px}
.card-val{font-size:24px;font-weight:500;color:#222}
.card-unit{font-size:11px;color:#888}
.bar-wrap{height:7px;background:#eee;border-radius:4px;margin-top:8px;overflow:hidden}
.bar-fill{height:100%;border-radius:4px;transition:width .5s,background .5s}
.alerts{margin-bottom:18px}
.al{padding:9px 14px;border-radius:7px;font-size:13px;
    font-weight:500;margin-bottom:6px}
.al-ok{background:#E1F5EE;color:#085041}
.al-warn{background:#FAEEDA;color:#633806}
.al-crit{background:#FCEBEB;color:#791F1F}
.chart-wrap{background:#fff;border-radius:10px;padding:16px;
            border:1px solid #e2e8f0;margin-bottom:18px}
.chart-title{font-size:13px;font-weight:500;color:#333;margin-bottom:12px}
.json-wrap{background:#1e1e2e;border-radius:10px;padding:14px;
           font-family:monospace;font-size:12px;color:#89ddff;
           margin-bottom:18px;overflow-x:auto}
.json-key{color:#89ddff}
.ts{font-size:11px;color:#888;margin-top:4px}
footer{text-align:center;font-size:11px;color:#aaa;padding:14px}
</style>
</head>
<body>
<header>
  <h1>IoT — Supervision Qualité de l'Air</h1>
  <div class="status"><span class="dot"></span>Système actif · http://localhost:5000/data</div>
</header>

<main>
  <!-- Sélecteur de scénario -->
  <div class="sc-bar" id="scBar">
    <span style="font-size:12px;color:#666;align-self:center;margin-right:4px">Scénario :</span>
    <button class="sc-btn active" onclick="setScenario('normal')">Air normal</button>
    <button class="sc-btn" onclick="setScenario('degrade')">Air dégradé</button>
    <button class="sc-btn" onclick="setScenario('danger_co')">Danger CO</button>
    <button class="sc-btn" onclick="setScenario('pic_pm')">Pic PM2.5</button>
  </div>

  <!-- Bannière AQI global -->
  <div class="aqi-banner" id="aqiBanner">Chargement...</div>

  <!-- 4 cartes métriques -->
  <div class="grid4">
    <div class="card">
      <div class="card-label">CO — MQ-7</div>
      <div class="card-val" id="vCO">—</div>
      <div class="card-unit">ppm · seuil 9</div>
      <div class="bar-wrap"><div class="bar-fill" id="bCO"></div></div>
    </div>
    <div class="card">
      <div class="card-label">CO₂ — MQ-135</div>
      <div class="card-val" id="vCO2">—</div>
      <div class="card-unit">ppm · seuil 1 000</div>
      <div class="bar-wrap"><div class="bar-fill" id="bCO2"></div></div>
    </div>
    <div class="card">
      <div class="card-label">PM2.5 — GP2Y1010</div>
      <div class="card-val" id="vPM">—</div>
      <div class="card-unit">µg/m³ · seuil 35</div>
      <div class="bar-wrap"><div class="bar-fill" id="bPM"></div></div>
    </div>
    <div class="card">
      <div class="card-label">AQI global (EPA)</div>
      <div class="card-val" id="vAQI">—</div>
      <div class="card-unit">Indice 0–500</div>
      <div class="bar-wrap"><div class="bar-fill" id="bAQI"></div></div>
    </div>
  </div>

  <!-- Alertes -->
  <div class="alerts" id="alerts"></div>

  <!-- Graphique historique AQI -->
  <div class="chart-wrap">
    <div class="chart-title">Historique AQI (60 dernières mesures · intervalle 3 s)</div>
    <canvas id="chartAQI" height="80"></canvas>
  </div>

  <!-- Graphique 3 polluants -->
  <div class="chart-wrap">
    <div class="chart-title">Évolution CO · CO₂ · PM2.5 (normalisé en % du seuil)</div>
    <canvas id="chartPollutants" height="80"></canvas>
  </div>

  <!-- JSON brut -->
  <div class="json-wrap">
    <div style="color:#a6e3a1;font-size:11px;margin-bottom:6px">
      GET http://localhost:5000/data  (simulation ESP8266)
    </div>
    <pre id="jsonOut"></pre>
    <div class="ts" id="jsonTs"></div>
  </div>
</main>

<footer>Simulation IoT Qualité Air · Python + Flask · Données générées par numpy</footer>

<script>
var histAQI = [], histCO = [], histCO2 = [], histPM = [], histLabels = [];
var maxPts = 60;

var ctxA = document.getElementById('chartAQI').getContext('2d');
var chartA = new Chart(ctxA, {
  type:'line',
  data:{labels:histLabels,
    datasets:[
      {label:'AQI', data:histAQI, borderColor:'#185FA5',
       backgroundColor:'rgba(24,95,165,0.08)', fill:true, tension:0.3,
       pointRadius:2, borderWidth:1.8},
      {label:'Seuil 50',  data:[], borderColor:'#BA7517',
       borderDash:[5,4], borderWidth:1, pointRadius:0},
      {label:'Seuil 100', data:[], borderColor:'#E24B4A',
       borderDash:[5,4], borderWidth:1, pointRadius:0},
    ]},
  options:{responsive:true, animation:{duration:200},
    plugins:{legend:{labels:{font:{size:10},boxWidth:14}}},
    scales:{y:{min:0,max:300,
      title:{display:true,text:'AQI',font:{size:10}}},
      x:{ticks:{maxTicksLimit:8,font:{size:9}}}}}
});

var ctxP = document.getElementById('chartPollutants').getContext('2d');
var chartP = new Chart(ctxP, {
  type:'line',
  data:{labels:histLabels,
    datasets:[
      {label:'CO % seuil',    data:histCO,  borderColor:'#185FA5',  tension:0.3, pointRadius:1, borderWidth:1.5, fill:false},
      {label:'CO₂ % seuil',   data:histCO2, borderColor:'#534AB7',  tension:0.3, pointRadius:1, borderWidth:1.5, fill:false},
      {label:'PM2.5 % seuil', data:histPM,  borderColor:'#993C1D',  tension:0.3, pointRadius:1, borderWidth:1.5, fill:false},
    ]},
  options:{responsive:true, animation:{duration:200},
    plugins:{legend:{labels:{font:{size:10},boxWidth:14}}},
    scales:{y:{min:0,
      title:{display:true,text:'% du seuil',font:{size:10}}},
      x:{ticks:{maxTicksLimit:8,font:{size:9}}}}}
});

function barColor(pct){
  if(pct<50) return '#1D9E75';
  if(pct<85) return '#BA7517';
  return '#E24B4A';
}

function aqiInfo(aqi){
  if(aqi<=50)  return {bg:'#E1F5EE',fg:'#085041',lbl:'BON'};
  if(aqi<=100) return {bg:'#FAEEDA',fg:'#633806',lbl:'MODÉRÉ'};
  if(aqi<=150) return {bg:'#FAC775',fg:'#412402',lbl:'MAUVAIS (sensibles)'};
  return              {bg:'#FCEBEB',fg:'#791F1F',lbl:'MAUVAIS / CRITIQUE'};
}

var n = 0;
function fetchData(){
  fetch('/data')
    .then(r=>r.json())
    .then(d=>{
      var pco  = Math.min(200, +(d.co_ppm  / 9    * 100).toFixed(0));
      var pco2 = Math.min(200, +(d.co2_ppm / 1000 * 100).toFixed(0));
      var ppm  = Math.min(200, +(d.pm25_ugm3 / 35  * 100).toFixed(0));
      var paqi = Math.min(100, +(d.aqi / 200 * 100).toFixed(0));

      document.getElementById('vCO').textContent  = d.co_ppm   + ' ppm';
      document.getElementById('vCO2').textContent = d.co2_ppm  + ' ppm';
      document.getElementById('vPM').textContent  = d.pm25_ugm3+ ' µg/m³';
      document.getElementById('vAQI').textContent = d.aqi;

      ['CO','CO2','PM','AQI'].forEach(function(k,i){
        var p=[pco,pco2,ppm,paqi][i];
        var el=document.getElementById('b'+k);
        el.style.width=p+'%'; el.style.background=barColor(p);
      });

      var info = aqiInfo(d.aqi);
      var b=document.getElementById('aqiBanner');
      b.style.background=info.bg; b.style.color=info.fg;
      b.textContent='AQI '+d.aqi+' — '+info.lbl+
        '  ·  Scénario : '+d.label;

      var al='';
      if(d.co_ppm>9) al+='<div class="al al-crit">ALERTE CO : '+d.co_ppm+' ppm > 9 ppm — Buzzer ON</div>';
      else if(d.co_ppm>5) al+='<div class="al al-warn">Attention CO : '+d.co_ppm+' ppm</div>';
      else al+='<div class="al al-ok">CO normal : '+d.co_ppm+' ppm</div>';

      if(d.co2_ppm>1000) al+='<div class="al al-crit">CO₂ élevé : '+d.co2_ppm+' ppm — Ventilation ON</div>';
      else if(d.co2_ppm>700) al+='<div class="al al-warn">CO₂ modéré : '+d.co2_ppm+' ppm</div>';
      else al+='<div class="al al-ok">CO₂ normal : '+d.co2_ppm+' ppm</div>';

      if(d.pm25_ugm3>35) al+='<div class="al al-crit">PM2.5 : '+d.pm25_ugm3+' µg/m³ — Purificateur ON</div>';
      else if(d.pm25_ugm3>20) al+='<div class="al al-warn">PM2.5 modéré : '+d.pm25_ugm3+' µg/m³</div>';
      else al+='<div class="al al-ok">PM2.5 normal : '+d.pm25_ugm3+' µg/m³</div>';
      document.getElementById('alerts').innerHTML=al;

      var lbl=(n*3)+'s';
      if(histLabels.length>=maxPts){
        histLabels.shift(); histAQI.shift();
        histCO.shift(); histCO2.shift(); histPM.shift();
      }
      histLabels.push(lbl);
      histAQI.push(d.aqi);
      histCO.push(pco); histCO2.push(pco2); histPM.push(ppm);

      var nPts=histLabels.length;
      chartA.data.datasets[1].data=Array(nPts).fill(50);
      chartA.data.datasets[2].data=Array(nPts).fill(100);
      chartA.update('none');
      chartP.update('none');
      n++;

      document.getElementById('jsonOut').textContent=
        JSON.stringify({co:d.co_ppm,co2:d.co2_ppm,
          pm25:d.pm25_ugm3,aqi:d.aqi,cat:d.categorie},null,2);
      document.getElementById('jsonTs').textContent=
        'Dernière mesure : '+d.timestamp;
    })
    .catch(()=>{
      document.getElementById('aqiBanner').textContent='En attente du serveur...';
    });
}

function setScenario(sc){
  fetch('/scenario/'+sc)
    .then(r=>r.json())
    .then(d=>{
      document.querySelectorAll('.sc-btn').forEach(b=>b.classList.remove('active'));
      event.target.classList.add('active');
      histLabels.length=0; histAQI.length=0;
      histCO.length=0; histCO2.length=0; histPM.length=0;
      n=0; chartA.update(); chartP.update();
    });
}

fetchData();
setInterval(fetchData, 3000);
</script>
</body>
</html>
"""

# ─── Lancement ───────────────────────────────────────────────
if __name__ == "__main__":
    t = threading.Thread(target=boucle_simulation, daemon=True)
    t.start()
    print("=" * 52)
    print("  IoT Qualité Air — Serveur de simulation")
    print("=" * 52)
    print("  Dashboard : http://localhost:5000")
    print("  API JSON  : http://localhost:5000/data")
    print("  Historique: http://localhost:5000/historique")
    print()
    print("  Changer scénario :")
    print("  /scenario/normal")
    print("  /scenario/degrade")
    print("  /scenario/danger_co")
    print("  /scenario/pic_pm")
    print()
    print("  Ctrl+C pour arrêter")
    print("=" * 52)
    app.run(debug=False, port=5000)
