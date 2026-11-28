import skimage.io as io
import matplotlib.pyplot as plt
from filters.color_filters import channel_filter

img = io.imread('SEKIRO.jpg')[:, :, :3]

fig, ax = plt.subplots(1, 2, figsize=(10, 5))
ax[0].imshow(img);                          ax[0].set_title('Before')
ax[1].imshow(channel_filter(img, "red"));   ax[1].set_title('After (Red)')
for a in ax: a.axis('off')
plt.show()