# Third-Party Notices

Original infrastructure templates, automation scripts, tests, CI workflows, and documentation in this repository are licensed under the MIT License (see [LICENSE](LICENSE)).

The static website files inside `website/` derive from the official Udacity `udacity-starter-website.zip` starter package and include the following third-party assets:

- **Start Bootstrap - Clean Blog v5.0.5** (`website/css/clean-blog.css`, `website/css/clean-blog.min.css`)
  - Copyright 2013-2019 Start Bootstrap
  - License: MIT (`https://github.com/BlackrockDigital/startbootstrap-clean-blog/blob/master/LICENSE`)
- **Bootstrap v4.3.1** (`website/vendor/bootstrap/`)
  - Copyright 2011-2019 The Bootstrap Authors, Twitter, Inc.
  - License: MIT
- **jQuery v3.3.1** (`website/vendor/jquery/jquery.min.js`)
  - Copyright JS Foundation and other contributors
  - License: MIT
- **Font Awesome Free** (`website/vendor/fontawesome-free/`)
  - See `website/vendor/fontawesome-free/LICENSE.txt` (CC BY 4.0 icons, SIL OFL 1.1 fonts, MIT code)
- **Starter Hero Photograph** (`website/img/van-336606_1280.jpg`)
  - Supplied inside the official Udacity starter website archive.

Note: macOS metadata files (`__MACOSX/`, `.DS_Store`), source maps (`.map`), and unused raw Font Awesome source folders (`svgs/`, `scss/`, `less/`, `sprites/`) were omitted from `website/` for clean S3 uploads and a smaller repository footprint. All runtime assets referenced by `index.html`, `post.html`, and CSS stylesheets are retained.
