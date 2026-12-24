# References

A bibliography for works actually invoked by the published notebooks. For a
practical link directory (datasets, documentation, and other
non-bibliographic resources), see [Resources](resources.md).

1. Gareth James, Daniela Witten, Trevor Hastie, Robert Tibshirani, and
   Jonathan Taylor (2023). *[An Introduction to Statistical Learning: with
   Applications in Python](https://hastie.su.domains/ISLP/ISLP_website.pdf.download.html)*.
   Springer.

2. Adriana Di Martino, David O'Connor, Bosi Chen, et al. (2017). "Enhancing
   studies of the connectome in autism using the autism brain imaging data
   exchange II." *Scientific Data*, 4, 170010.
   [DOI: 10.1038/sdata.2017.10](https://doi.org/10.1038/sdata.2017.10).
   The original publication for the ABIDE II dataset; see
   [Resources](resources.md) for the dataset's own official site and the
   course's curated data exports.

3. R. A. I. Bethlehem, J. Seidlitz, S. R. White, et al. (2022). "Brain
   charts for the human lifespan." *Nature*, 604, 525-533.
   [DOI: 10.1038/s41586-022-04554-y](https://doi.org/10.1038/s41586-022-04554-y).
   Cited in Exercise 5 (Regularization and feature selection).

4. A. B. Storsve, A. M. Fjell, C. K. Tamnes, L. T. Westlye, K. Overbye,
   H. W. Aasland, and K. B. Walhovd (2014). "Differential longitudinal
   changes in cortical thickness, surface area and volume across the adult
   life span: regions of accelerating and decelerating change." *Journal of
   Neuroscience*, 34(25), 8488-8498.
   [DOI: 10.1523/JNEUROSCI.0391-14.2014](https://doi.org/10.1523/JNEUROSCI.0391-14.2014).
   Cited in Exercise 5 (Regularization and feature selection).

5. J. V. Haxby, M. I. Gobbini, M. L. Furey, A. Ishai, J. L. Schouten, and
   P. Pietrini (2001). "Distributed and overlapping representations of
   faces and objects in ventral temporal cortex." *Science*, 293(5539),
   2425-2430.
   [DOI: 10.1126/science.1063736](https://doi.org/10.1126/science.1063736).
   Cited in Exercise 11 (Embeddings and Representational Similarity
   Analysis), both for the neural response patterns and for the original
   visual stimulus images Exercise 11's CNN section processes; see
   [Resources](resources.md) for the dataset's own distribution page and
   the course's curated export.

6. N. Kriegeskorte, M. Mur, and P. Bandettini (2008). "Representational
   similarity analysis -- connecting the branches of systems
   neuroscience." *Frontiers in Systems Neuroscience*, 2, 4.
   [DOI: 10.3389/neuro.06.004.2008](https://doi.org/10.3389/neuro.06.004.2008).
   The RSA method Exercise 11 uses throughout, including to compare a
   CNN's representation against the brain's.

7. K. He, X. Zhang, S. Ren, and J. Sun (2016). "Deep residual learning for
   image recognition." *Proceedings of the IEEE Conference on Computer
   Vision and Pattern Recognition (CVPR)*, 770-778.
   [DOI: 10.1109/CVPR.2016.90](https://doi.org/10.1109/CVPR.2016.90).
   The ResNet architecture (ResNet-18, pretrained on ImageNet) Exercise 11
   uses as its CNN embedding source, via `torchvision`.
