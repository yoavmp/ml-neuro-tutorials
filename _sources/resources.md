# Resources

For citable works, see [References](references.md).

## Course text

- [An Introduction to Statistical Learning: with Applications in Python](https://hastie.su.domains/ISLP/ISLP_website.pdf.download.html) --
  the official, freely available PDF edition used throughout this course.
- [statlearning.com](https://www.statlearning.com/) -- the book's official
  hub (editions, data, and code for both the R and Python versions).

## Datasets and data provenance

- [ABIDE II](https://fcon_1000.projects.nitrc.org/indi/abide/abide_II.html) --
  the official Autism Brain Imaging Data Exchange II site. Exercises 1-9
  all work with ABIDE II phenotypic and derived cortical-thickness data.
- [ABIDE II Phenotypic Data Legend](https://fcon_1000.projects.nitrc.org/indi/abide/ABIDEII_Data_Legend.pdf) --
  the official column/field definitions for the ABIDE II phenotypic tables.
- [NeuroHackademy 2020 machine-learning tutorial data](https://github.com/neurohackademy/nh2020-curriculum/tree/master/tu-machine-learning-yarkoni/data) --
  background/source material from [Prof. Tal Yarkoni](https://talyarkoni.org/)'s
  workshop at [NeuroHackademy](https://neurohackademy.org/) 2020.
- This course's own <a href="lite/files/data/abide_age_brain.csv"><code>abide_age_brain.csv</code></a>,
  <a href="lite/files/data/abide_age_brain_demographics.csv"><code>abide_age_brain_demographics.csv</code></a>,
  and <a href="lite/files/data/abide_phenotypes.csv"><code>abide_phenotypes.csv</code></a> --
  subsets built from the ABIDE II source above, using the columns each
  exercise requires.
- [Haxby et al. (2001) dataset](https://www.pymvpa.org/datadb/haxby2001.html) --
  the PyMVPA project's distribution page (data, documentation, and license).
  Licensed CC BY-SA 3.0 (Creative Commons Attribution-ShareAlike 3.0);
  Exercise 11 uses subject 2's neural data, and the original visual
  stimulus images themselves (same dataset, same license).
- This course's own <a href="lite/files/data/haxby_rsa_patterns.manifest.json"><code>haxby_rsa_patterns.manifest.json</code></a> --
  the extraction method, provenance, and license for the small, derived
  run x category x voxel export Exercise 11 loads.
- [ImageNet](https://www.image-net.org/) -- the 1.2-million-image, 1,000-
  category dataset the pretrained ResNet-18 used in Exercise 11 was
  trained on (training performed by `torchvision`, not by this course).

## Python and Jupyter documentation

- [NumPy documentation](https://numpy.org/doc/stable/)
- [pandas documentation](https://pandas.pydata.org/docs/)
- [Matplotlib documentation](https://matplotlib.org/stable/)
- [scikit-learn documentation](https://scikit-learn.org/stable/) -- the
  modeling library used throughout Exercises 1-9.
- [ipywidgets documentation](https://ipywidgets.readthedocs.io/) -- powers
  every notebook-native interactive activity in this course.
- [JupyterLite documentation](https://jupyterlite.readthedocs.io/) -- the
  in-browser notebook platform this site's exercises run on.
- [Google Colab](https://colab.research.google.com/) -- an alternative way
  to run a downloaded exercise notebook outside the browser platform above.
- [PyTorch documentation](https://pytorch.org/docs/stable/) -- the deep
  learning library used in Exercises 10 and 11, both of which run in
  Colab or local Jupyter only (see [Introduction](intro.md) for
  installation).
- [torchvision documentation](https://pytorch.org/vision/stable/index.html) --
  pretrained models (ResNet-18) and image preprocessing, used in
  Exercise 11.
- [nilearn documentation](https://nilearn.github.io/stable/index.html) --
  used in Exercise 11 to download the original Haxby stimulus images.
