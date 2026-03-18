import { imageHandlerCache } from "./baseCacheHandler.js";
import { imageHandler, BASE } from "./baseHandler.js";
import { addScrollEvenListener, cacheHasItem, getFromStorage } from "./util.js";

//Styling
// import "../css/style.css";
// import "../css/dropzone.css"; //Doesnt work some reason.

//Images
import Deer from "../images/Deer.svg";
import Tux from "../images/tux.svg";
import Epl from "../images/epl-icon.svg";
import Dragon from "../images/dragon.svg";

const imageNames = {
  deer: Deer,
  epl: Epl,
  tux: Tux,
  dragon: Dragon,
};

for (let n in imageNames) {
  document.getElementById(n).src = imageNames[n]; //Adding source to image, as webpack.

  imageNames[n] = decodeURIComponent(imageNames[n]);
  imageNames[n] = imageNames[n].slice(imageNames[n].indexOf("<svg"));

  //Add event listener for click on each image.
  document.getElementById(n).addEventListener("click", (e) => {
    e.preventDefault();
    BASE.removeP5();
    handleCache(n);
  });
}

//Start with deer being drawn.
window.addEventListener(
  "load",
  (e) => {
    e.preventDefault();
    handleCache("deer");
  },
  { once: true },
);

//Add event listener to some canvases, only animate when in viewbox.
addScrollEvenListener(BASE);

function handleCache(key) {
  //Check cache for entry.
  if (cacheHasItem(key)) {
    const cachEntry = getFromStorage(key);
    imageHandlerCache(BASE, cachEntry.fourierX, cachEntry.fourierY);
  } else {
    imageHandler(key, imageNames[key]);
  }
}
