# Namra Acharya, portfolio

A static site. Open `index.html` through any web server, or push to `main`: the workflow in `.github/workflows/deploy.yml` puts `index.html`, `css`, `js` and `assets` on GitHub Pages.

- `index.html` holds every page. Each has its own address: `#work`, `#churn`, `#recomind`, `#eeg`, `#car`, `#pipeline`, `#iris`, `#shankhya`, `#lab`, `#about`, `#contact`, `#resume`.
- `css/site.css` holds the look. The colours are at the top.
- `js/stage.js` plays a rendered sequence like a physical object. `js/land.js` is the live 3D lab. `js/site.js` has the pages and the working models.
- `assets/media/` holds the rendered frames: four to a file for the project pages, twelve to a file for the previews.
- `blender/` holds the Blender source. `models.py` builds every object, `studio.py` has the materials and lights, and `render.py` renders them:

      python blender/render.py churn out 1040 780 14 n28

The email address appears in `index.html` and once in `js/site.js` (the copy button).
Three.js r128 (MIT licence) is in `js/vendor/`.

The certificates and the résumé PDF are in `assets/`.
