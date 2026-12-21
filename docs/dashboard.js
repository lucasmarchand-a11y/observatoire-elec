// Dashboard de l'Observatoire élec
// 1. télécharge les CSV de docs/data/ (chemins RELATIFS, indispensable sur GitHub Pages)
// 2. calcule les indicateurs
// 3. dessine les graphiques avec Chart.js
// Les CSV sont en UTC, tout l'affichage est converti en heure de Paris.

const FUSEAU = "Europe/Paris";
const JOURS_AFFICHES = 7;

// ---------- Outils de format (français, heure de Paris) ----------

const formatPrix = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 1 });
const formatEtiquette = new Intl.DateTimeFormat("fr-FR", {
  timeZone: FUSEAU, weekday: "short", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit",
});
const formatComplet = new Intl.DateTimeFormat("fr-FR", { timeZone: FUSEAU, dateStyle: "full", timeStyle: "short" });
// "en-CA" donne une date au format AAAA-MM-JJ, pratique pour comparer des jours
const formatJour = new Intl.DateTimeFormat("en-CA", { timeZone: FUSEAU, year: "numeric", month: "2-digit", day: "2-digit" });
// "en-GB" donne juste le nombre ("03"), alors que "fr-FR" donnerait "03 h"
const formatHeure = new Intl.DateTimeFormat("en-GB", { timeZone: FUSEAU, hour: "2-digit", hourCycle: "h23" });

// ---------- Lecture des CSV ----------

// Télécharge un CSV et le transforme en tableau d'objets : [{horodatage_utc: Date, prix_eur_mwh: 81.2}, ...]
async function chargerCsv(chemin) {
  // cache "no-cache" : le navigateur vérifie toujours s'il existe une version plus récente
  const reponse = await fetch(chemin, { cache: "no-cache" });
  if (!reponse.ok) throw new Error(`Impossible de lire ${chemin} (erreur ${reponse.status})`);
  const texte = await reponse.text();

  // /\r?\n/ : accepte les fins de ligne Windows (\r\n) comme Linux (\n)
  const lignes = texte.trim().split(/\r?\n/);
  const entetes = lignes[0].split(",");
  return lignes.slice(1).map((ligne) => {
    const valeurs = ligne.split(",");
    const objet = {};
    entetes.forEach((nom, i) => {
      if (nom === "horodatage_utc") objet[nom] = new Date(valeurs[i]);
      // Other timestamp columns (e.g. horodatage_paris) stay as text
      else if (nom.startsWith("horodatage_")) objet[nom] = valeurs[i];
      else objet[nom] = parseFloat(valeurs[i]);
    });
    return objet;
  });
}

// Garde seulement les lignes à partir de "maintenant moins N jours"
function depuisNJours(lignes, n) {
  const limite = Date.now() - n * 24 * 3600 * 1000;
  return lignes.filter((l) => l.horodatage_utc.getTime() >= limite);
}

// ---------- Indicateurs ----------

function moyenne(nombres) {
  return nombres.reduce((somme, x) => somme + x, 0) / nombres.length;
}

function afficherIndicateurs(prix) {
  // Prix des 7 derniers jours jusqu'à maintenant (on exclut demain)
  const maintenant = Date.now();
  const passe = depuisNJours(prix, JOURS_AFFICHES).filter((l) => l.horodatage_utc.getTime() <= maintenant);
  const valeurs = passe.map((l) => l.prix_eur_mwh);

  if (valeurs.length > 0) {
    document.getElementById("kpi-moyen").textContent = `${formatPrix.format(moyenne(valeurs))} €/MWh`;
    document.getElementById("kpi-minmax").textContent =
      `${formatPrix.format(Math.min(...valeurs))} / ${formatPrix.format(Math.max(...valeurs))} €/MWh`;
  }

  // Demain, en heure de Paris
  const demain = formatJour.format(new Date(maintenant + 24 * 3600 * 1000));
  const prixDemain = prix.filter((l) => formatJour.format(l.horodatage_utc) === demain);

  const zone = document.getElementById("kpi-demain");
  if (prixDemain.length === 0) {
    zone.textContent = "Pas encore publiés (vers 13 h).";
    return;
  }

  // Les prix sont au quart d'heure : on fait la moyenne par heure (4 valeurs par heure)
  const parHeure = {};
  prixDemain.forEach((l) => {
    const h = formatHeure.format(l.horodatage_utc); // "00" à "23"
    (parHeure[h] = parHeure[h] || []).push(l.prix_eur_mwh);
  });
  const heures = Object.entries(parHeure)
    .map(([h, liste]) => ({ heure: Number(h), prix: moyenne(liste) }))
    .sort((a, b) => a.prix - b.prix)
    .slice(0, 4)
    .sort((a, b) => a.heure - b.heure); // on réaffiche dans l'ordre de la journée

  zone.innerHTML = heures
    .map((x) => `${String(x.heure).padStart(2, "0")} h - ${String(x.heure + 1).padStart(2, "0")} h : <strong>${formatPrix.format(x.prix)} €/MWh</strong>`)
    .join("<br>");
}

// ---------- Graphiques ----------

// Réglages communs à tous les graphiques
const optionsCommunes = {
  responsive: true,
  maintainAspectRatio: false,
  animation: false,
  interaction: { mode: "index", intersect: false }, // l'infobulle montre toutes les séries à la même heure
  elements: { point: { radius: 0 } },                 // pas de points : trop de données
  scales: { x: { ticks: { maxTicksLimit: 8, maxRotation: 0 } } },
};

function etiquettes(lignes) {
  return lignes.map((l) => formatEtiquette.format(l.horodatage_utc));
}

function graphiquePrix(prix) {
  const lignes = depuisNJours(prix, JOURS_AFFICHES); // inclut demain s'il est publié
  new Chart(document.getElementById("graphique-prix"), {
    type: "line",
    data: {
      labels: etiquettes(lignes),
      datasets: [{ label: "Prix (€/MWh)", data: lignes.map((l) => l.prix_eur_mwh),
                   borderColor: "#0b7a75", borderWidth: 1.5, stepped: true }],
    },
    options: optionsCommunes,
  });
}

function graphiqueProduction(mix) {
  const lignes = depuisNJours(mix, JOURS_AFFICHES);
  const filieres = [
    { colonne: "nucleaire_mw", nom: "Nucléaire", couleur: "#e6b422" },
    { colonne: "hydraulique_mw", nom: "Hydraulique", couleur: "#2b6cb0" },
    { colonne: "eolien_mw", nom: "Éolien", couleur: "#38a169" },
    { colonne: "solaire_mw", nom: "Solaire", couleur: "#f6ad55" },
    { colonne: "gaz_mw", nom: "Gaz", couleur: "#a0aec0" },
  ];
  new Chart(document.getElementById("graphique-production"), {
    type: "line",
    data: {
      labels: etiquettes(lignes),
      datasets: filieres.map((f) => ({
        label: f.nom,
        data: lignes.map((l) => l[f.colonne]),
        borderColor: f.couleur,
        backgroundColor: f.couleur,
        borderWidth: 0,
        fill: true, // remplit sous la courbe : avec "stacked", cela donne un graphique empilé
      })),
    },
    options: { ...optionsCommunes, scales: { ...optionsCommunes.scales, y: { stacked: true, beginAtZero: true } } },
  });
}

function graphiqueCo2(mix) {
  const lignes = depuisNJours(mix, JOURS_AFFICHES);
  new Chart(document.getElementById("graphique-co2"), {
    type: "line",
    data: {
      labels: etiquettes(lignes),
      datasets: [{ label: "g CO2 / kWh", data: lignes.map((l) => l.taux_co2_g_kwh),
                   borderColor: "#616e7c", borderWidth: 1.5 }],
    },
    options: optionsCommunes,
  });
}

// ---------- Programme principal ----------

async function demarrer() {
  try {
    // Les deux téléchargements partent en même temps
    // prix.csv est facultatif : tant que la collecte ENTSO-E n'existe pas, on affiche quand même éCO2mix
    const [prix, mix] = await Promise.all([
      chargerCsv("data/prix.csv").catch(() => null),
      chargerCsv("data/eco2mix.csv"),
    ]);

    if (prix) {
      afficherIndicateurs(prix);
      graphiquePrix(prix);
    } else {
      document.getElementById("message").textContent =
        "Prix pas encore disponibles (collecte ENTSO-E à venir) : seules les données éCO2mix sont affichées.";
    }
    graphiqueProduction(mix);
    graphiqueCo2(mix);

    // Date de la donnée éCO2mix la plus récente
    const derniere = mix[mix.length - 1].horodatage_utc;
    document.getElementById("maj").textContent = formatComplet.format(derniere);
  } catch (erreur) {
    document.getElementById("message").textContent =
      "Erreur de chargement des données : " + erreur.message +
      ". En local, ouvre la page avec Live Server (pas en double-cliquant le fichier).";
    console.error(erreur);
  }
}

demarrer();
