````md
# Corrections – admin.html

## 1. Rafraîchissement incohérent des slots
**Problème :**
- `loadSlots()` est appelé juste après `addFilm()`
- Or le film n’est ajouté en base qu’après encodage

**Correction :**
- Ne pas rafraîchir immédiatement
- Ou afficher un état "en cours"

**Option simple :**
```js
setTimeout(loadSlots, 5000);
````

---

## 2. Absence de gestion d’état "encoding"

**Problème :**

* Aucun indicateur visuel pendant l’encodage
* UX confuse (film n’apparaît pas immédiatement)

**Correction recommandée :**

* Ajouter un statut côté backend (`encoding`)
* Ou afficher message persistant côté frontend

---

## 3. Gestion d’erreur fetch insuffisante

**Problème :**

* `.then(r => r.json())` sans vérifier `r.ok`
* Peut planter silencieusement

**Correction :**

```js
const res = await fetch(...);
if (!res.ok) throw new Error("Erreur API");
const data = await res.json();
```

---

## 4. Sécurité XSS partielle

**Problème :**

* `esc()` ne protège pas contre `"` ou `'`

**Correction :**

```js
function esc(s) {
  return String(s ?? "")
    .replace(/&/g,"&amp;")
    .replace(/</g,"&lt;")
    .replace(/>/g,"&gt;")
    .replace(/"/g,"&quot;")
    .replace(/'/g,"&#39;");
}
```

---

## 5. Double appel API inutile

**Problème :**

```js
fetch("/api/admin/slots")
fetch("/api/films")
```

* Peut être fusionné côté backend

**Amélioration :**

* Créer endpoint unique `/api/admin/full_state`

---

## 6. Mauvaise UX sur suppression

**Problème :**

* Suppression silencieuse sans feedback

**Correction :**

```js
setStatus("add-status", "Suppression...", "");
```

---

## 7. Token stocké en variable globale

**Problème :**

* Perdu au refresh
* Pas persistant

**Correction :**

```js
localStorage.setItem("admin_token", ADMIN_TOKEN);
ADMIN_TOKEN = localStorage.getItem("admin_token");
```

---

## 8. Aucun timeout / retry réseau

**Problème :**

* Si backend lent → blocage UI

**Correction :**

* Ajouter timeout ou message "chargement long"

---

## 9. Accessibilité faible

**Problème :**

* Pas de `label for`
* Boutons sans aria

**Correction :**

* Associer labels correctement
* Ajouter `aria-label`

---

## 10. Mauvaise séparation logique UI/API

**Problème :**

* Toute la logique dans un seul script

**Amélioration :**

* Séparer :

  * API client
  * UI rendering
  * state management

---

## 11. Gestion archive fragile

**Problème :**

```js
if (!files.length)
```

* casse si erreur backend (objet au lieu de tableau)

**Correction :**

```js
if (!Array.isArray(files) || !files.length)
```

---

## 12. Pas de désactivation bouton pendant action

**Problème :**

* Double clic possible → double requête

**Correction :**

```js
btn.disabled = true;
```

---

## 13. Injection possible dans data-path

**Problème :**

```html
data-path="${esc(f.path)}"
```

* reste risqué selon usage

**Correction :**

* valider côté backend uniquement
* éviter confiance frontend

---

## 14. Modal non fermée avec ESC

**Amélioration UX :**

```js
document.addEventListener("keydown", e => {
  if (e.key === "Escape") closeModal();
});
```

---

## 15. Scroll inutile agressif

**Problème :**

```js
scrollIntoView({ behavior: "smooth" });
```

* peut gêner utilisateur

**Option :**

* rendre optionnel

---

## 16. Pas de feedback après édition

**Problème :**

* `saveEdit()` ne confirme rien

**Correction :**

```js
setStatus("add-status", "✓ Modifications enregistrées", "ok");
```

---

## 17. Chargement initial peu robuste

**Problème :**

* pas de gestion erreur dans `loadSlots()`

**Correction :**

* try/catch autour des fetch

---

## 18. HTML : attributs manquants

**Problème :**

* champs sans `required`

**Correction :**

```html
<input required>
```

---

## 19. Mauvaise gestion du boolean sous-titres

**Problème :**

* mélange `0/1` et bool JS

**Correction :**

* uniformiser côté API (bool)

---

## 20. Architecture globale

**Limite actuelle :**

* pas de système de jobs
* pas de suivi encodage

**Amélioration recommandée :**

* queue (Redis + worker)
* statut en base (`pending / encoding / done / error`)

```
```
