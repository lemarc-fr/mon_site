# Imports
import re
from collections import defaultdict
from datetime import datetime

import emoji
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from wordcloud import WordCloud


def analyser_chat_whatsapp(fichiertxt, datedebut, dossiersortie):
    lignes_stats = []
    compteur = 0
    # === CONFIGURATION ===
    FORMAT_DATE = "%d/%m/%Y, %H:%M"
    plt.rcParams["font.family"] = "Segoe UI Emoji"
    ligne_pattern = r"^\d{2}/\d{2}/\d{4}, \d{2}:\d{2} - "
    message_pattern = r"^(\d{2}/\d{2}/\d{4}, \d{2}:\d{2}) - ([^:]+): (.+)"

    # === INITIALISATION DES DONNÉES ===
    messages_par_jour = defaultdict(lambda: defaultdict(int))
    caracteres_par_jour = defaultdict(lambda: defaultdict(int))
    medias_par_jour = defaultdict(lambda: defaultdict(int))
    emojis_par_jour = defaultdict(lambda: defaultdict(int))
    heures_messages = defaultdict(int)
    jours_semaine_messages = defaultdict(int)
    timestamps = []

    plus_grand_message = ""
    auteur_plus_grand_message = ""
    taille_plus_grand_message = 0

    # === FONCTION POUR COMPTER LES EMOJIS ===
    def count_emojis(text):
        return sum(1 for char in text if char in emoji.EMOJI_DATA)

    # === CHARGEMENT ET RECONSTRUCTION DES MESSAGES ===
    with open(fichiertxt, encoding="utf-8") as f:
        lignes = f.readlines()

    messages = []
    message_en_cours = ""
    for ligne in lignes:
        if re.match(ligne_pattern, ligne):
            if message_en_cours:
                messages.append(message_en_cours.strip())
            message_en_cours = ligne.strip()
        else:
            message_en_cours += " " + ligne.strip()
    if message_en_cours:
        messages.append(message_en_cours.strip())

    # === EXTRACTION DES MESSAGES ===
    messages_parses = []
    for message in messages:
        match = re.match(message_pattern, message)
        if match:
            date_str, auteur, contenu = match.groups()
            try:
                date = datetime.strptime(date_str, FORMAT_DATE)
            except ValueError:
                continue
            messages_parses.append((date, auteur, contenu))

    if not messages_parses:
        with open(f"{dossiersortie}/statistiques.txt", "w", encoding="utf-8") as f:
            f.write(
                "❌ Aucun message reconnu dans l'export. Vérifie qu'il s'agit bien d'un export "
                "WhatsApp Android (format « JJ/MM/AAAA, HH:MM - Auteur: message »)."
            )
        return

    # Si la date de début exclut tous les messages, on analyse toute la discussion
    premier = min(date for date, _, _ in messages_parses)
    dernier = max(date for date, _, _ in messages_parses)
    if dernier < datedebut:
        lignes_stats.append(
            f"⚠️ Aucun message après le {datedebut:%d/%m/%Y} (la discussion va du "
            f"{premier:%d/%m/%Y} au {dernier:%d/%m/%Y}) : toute la discussion est analysée."
        )
        datedebut = premier

    # === ANALYSE DES MESSAGES ===
    for date, auteur, contenu in messages_parses:
        if date >= datedebut:
            jour = date.date()
            messages_par_jour[auteur][jour] += 1
            caracteres_par_jour[auteur][jour] += len(contenu)
            emojis_par_jour[auteur][jour] += count_emojis(contenu)
            if "<Médias omis>" in contenu or "<Media omitted>" in contenu:
                medias_par_jour[auteur][jour] += 1
            heure = date.hour
            tranche = (heure // 2) * 2
            heures_messages[tranche] += 1
            jours_semaine_messages[date.strftime("%A")] += 1
            timestamps.append(date)

            if len(contenu) > taille_plus_grand_message:
                taille_plus_grand_message = len(contenu)
                plus_grand_message = contenu
                auteur_plus_grand_message = auteur

    # === CONVERTIR EN DATAFRAMES ===
    def to_dataframe(dictionnaire):
        data = defaultdict(dict)
        for auteur in dictionnaire:
            for jour in dictionnaire[auteur]:
                data[jour][auteur] = dictionnaire[auteur][jour]
        df = pd.DataFrame.from_dict(data, orient="index").fillna(0).sort_index()
        df["Total"] = df.sum(axis=1)
        return df

    df_messages = to_dataframe(messages_par_jour)
    df_caracteres = to_dataframe(caracteres_par_jour)
    df_medias = to_dataframe(medias_par_jour)
    df_emojis = to_dataframe(emojis_par_jour)

    # === MOYENNE DE CARACTÈRES PAR MESSAGE ===
    df_moyenne_caracteres = df_caracteres.copy()
    for col in df_messages.columns:
        df_moyenne_caracteres[col] = df_caracteres[col] / df_messages[col]
    df_moyenne_caracteres = df_moyenne_caracteres.fillna(0)

    # === TOP 10 AUTEURS ===
    if "Total" in df_messages.columns:
        top_10 = (
            df_messages.drop(columns="Total")
            .sum()
            .sort_values(ascending=False)
            .head(10)
            .index.tolist()
        )
    else:
        top_10 = df_messages.sum().sort_values(ascending=False).head(10).index.tolist()

    # Si aucun top_10 n'a été détecté
    if not top_10:
        lignes_stats.append(
            "❌ Aucun auteur détecté. Vérifie que le fichier contient des messages valides après la date définie."
        )
        return

    # === STATISTIQUES GÉNÉRALES ===
    lignes_stats.append("\n📊 STATISTIQUES GÉNÉRALES")
    lignes_stats.append("-" * 40)

    total_messages = df_messages["Total"].sum()
    total_jours = (df_messages.index[-1] - df_messages.index[0]).days + 1
    utilisateurs = df_messages.columns.drop("Total").tolist()
    total_caracteres = df_caracteres["Total"].sum()
    moyenne_messages_jour = total_messages / total_jours
    moyenne_longueur_message = total_caracteres / total_messages

    plus_bavard_msg = df_messages.drop(columns="Total").sum().idxmax()
    plus_bavard_chars = df_caracteres.drop(columns="Total").sum().idxmax()

    lignes_stats.append(f"🧑‍🤝‍🧑 Nombre d'utilisateurs : {len(utilisateurs)}")
    lignes_stats.append(
        f"🗓️ Période analysée       : {df_messages.index[0]} → {df_messages.index[-1]}"
    )
    lignes_stats.append(f"💬 Total messages         : {int(total_messages)}")
    lignes_stats.append(f"🧠 Total caractères       : {int(total_caracteres)}")
    lignes_stats.append(f"📈 Moyenne messages/jour : {moyenne_messages_jour:.2f}")
    lignes_stats.append(f"✍️ Longueur moyenne msg   : {moyenne_longueur_message:.2f} caractères")
    lignes_stats.append(f"🏆 Utilisateur le + bavard (messages) : {plus_bavard_msg}")
    lignes_stats.append(f"🏆 Utilisateur le + bavard (caractères) : {plus_bavard_chars}")

    lignes_stats.append("\n🚀 Le plus gros message :")
    lignes_stats.append(f"👤 Auteur : {auteur_plus_grand_message}")
    lignes_stats.append(f"📏 Taille : {taille_plus_grand_message} caractères")
    lignes_stats.append(f"💬 Message : {plus_grand_message[:300]}...")

    # === ANALYSES SUPPLÉMENTAIRES ===

    # 1. Moyenne des messages par tranche horaire (2h)
    lignes_stats.append("\n⏰ Moyenne des messages par tranche horaire (2h) :")
    tranches = sorted(heures_messages.keys())
    total_jours_uniques = len(df_messages.index)
    for tranche in tranches:
        moyenne = heures_messages[tranche] / total_jours_uniques
        lignes_stats.append(f"{tranche:02d}h - {tranche+2:02d}h : {moyenne:.2f} messages/jour")

    # 2. Moyenne des messages par jour de la semaine
    lignes_stats.append("\n📅 Moyenne des messages par jour de la semaine :")
    for jour in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]:
        count = jours_semaine_messages[jour]
        occurences = sum(1 for d in df_messages.index if d.strftime("%A") == jour)
        moyenne = count / occurences if occurences > 0 else 0
        lignes_stats.append(f"{jour} : {moyenne:.2f} messages")

    # 3. Délai moyen entre deux messages
    if len(timestamps) >= 2:
        timestamps.sort()
        delais = [
            (t2 - t1).total_seconds() for t1, t2 in zip(timestamps, timestamps[1:], strict=False)
        ]
        moyenne_delai = sum(delais) / len(delais)
        minutes = moyenne_delai / 60
        lignes_stats.append(f"\n⏳ Délai moyen entre deux messages : {minutes:.2f} minutes")

    # === AFFICHAGE DES GRAPHIQUES (amélioré) ===
    fig, axes = plt.subplots(4, 1, figsize=(16, 18), sharex=True)

    def plot_subplot(ax, df, title, ylabel):
        width = 1.5
        dates = df.index
        auteurs_valides = [a for a in top_10 if a in df.columns]
        n = len(auteurs_valides)
        for i, auteur in enumerate(auteurs_valides):
            offset = (i - n / 2) * (width / n)
            bars = [d + pd.Timedelta(days=offset) for d in dates]
            ax.bar(bars, df[auteur], width=width / n, label=auteur, align="center", alpha=0.8)
        ax.set_title(title, fontsize=14)
        ax.set_ylabel(ylabel)
        ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), title="Utilisateurs")

    plot_subplot(axes[0], df_messages, "📨 Nombre de messages par jour", "Messages")
    plot_subplot(axes[1], df_medias, "🖼️ Nombre de médias par jour", "Médias")
    plot_subplot(
        axes[2],
        df_moyenne_caracteres,
        "✍️ Moyenne de caractères par message",
        "Caractères / message",
    )
    plot_subplot(axes[3], df_emojis, "😊 Nombre d'emojis par jour", "Emojis")

    axes[3].set_xlabel("Date")
    plt.xticks(rotation=45)
    plt.tight_layout(rect=[0, 0, 0.85, 1])
    plt.savefig(f"{dossiersortie}/image_{compteur}.png")
    compteur += 1
    plt.close()

    # === NUAGES DE MOTS ===
    texte_complet = " ".join(
        [re.sub(r"[^a-zA-ZÀ-ÿ\s]", "", m.split(":", 1)[-1]) for m in messages if ":" in m]
    )
    wordcloud = WordCloud(width=800, height=400, background_color="white").generate(texte_complet)
    plt.figure(figsize=(10, 5))
    plt.imshow(wordcloud, interpolation="bilinear")
    plt.axis("off")
    plt.title("🧠 Nuage de mots")
    plt.savefig(f"{dossiersortie}/image_{compteur}.png")
    compteur += 1
    plt.close()

    # === ACTIVITÉ HEURE × JOUR (HEATMAP) ===
    heatmap_data = pd.DataFrame(
        0,
        index=range(24),
        columns=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    )
    for t in timestamps:
        heatmap_data.loc[t.hour, t.strftime("%A")] += 1
    plt.figure(figsize=(10, 6))
    sns.heatmap(heatmap_data, cmap="YlGnBu", linewidths=0.5, annot=True, fmt=".0f")
    plt.title("🌡️ Activité par heure et jour de la semaine")
    plt.ylabel("Heure")
    plt.xlabel("Jour de la semaine")
    plt.savefig(f"{dossiersortie}/image_{compteur}.png")
    compteur += 1
    plt.close()

    # === TEXTES VS MÉDIAS ===
    total_medias = df_medias["Total"].sum()
    total_textes = df_messages["Total"].sum() - total_medias
    plt.pie(
        [total_textes, total_medias],
        labels=["Textes", "Médias"],
        autopct="%1.1f%%",
        startangle=90,
        colors=["#66b3ff", "#ff9999"],
    )
    plt.title("📊 Répartition Textes / Médias")
    plt.axis("equal")
    plt.savefig(f"{dossiersortie}/image_{compteur}.png")
    compteur += 1
    plt.close()

    # == Auteurs ==
    top_auteurs = df_messages.drop(columns="Total").sum().sort_values(ascending=False).head(10)

    plt.figure(figsize=(10, 6))
    sns.barplot(x=top_auteurs.values, y=top_auteurs.index, palette="viridis")
    plt.title("🏆 Top 10 des auteurs par nombre de messages")
    plt.xlabel("Nombre de messages")
    plt.ylabel("Auteur")
    plt.grid(axis="x", linestyle="--", alpha=0.4)

    plt.tight_layout()
    plt.savefig(f"{dossiersortie}/image_{compteur}.png")
    compteur += 1
    plt.close()

    with open(f"{dossiersortie}/statistiques.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lignes_stats))
