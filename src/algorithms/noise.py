import numpy as np
import cv2
from PIL import Image


# ==========================================
# 1. Salt & Pepper Noise
# ==========================================
# Idea: give every pixel a random number between 0 and 1.
# Small numbers become white (salt), slightly bigger ones become black (pepper).

def add_salt_pepper_noise(image, amount=0.1):
    noisy = image.copy()

    # one random number per pixel (height x width)
    rand = np.random.rand(image.shape[0], image.shape[1])

    # half of the noisy pixels are salt, half are pepper
    noisy[rand < amount / 2] = 255                          # salt  (white)
    noisy[(rand >= amount / 2) & (rand < amount)] = 0       # pepper (black)

    return noisy


# ==========================================
# 2. Gaussian Noise
# ==========================================
# Idea: add random values from a bell curve (normal distribution) to every pixel.

def add_gaussian_noise(image, mean=0, sigma=25):
    noise = np.random.normal(mean, sigma, image.shape)

    noisy = image.astype(np.float32) + noise    # float so values can go below 0 / above 255
    noisy = np.clip(noisy, 0, 255)              # bring values back to 0..255

    return noisy.astype(np.uint8)


# ==========================================
# 3. Speckle Noise
# ==========================================
# Idea: like Gaussian, but the noise is multiplied by the pixel value
# (bright pixels get more noise, dark pixels get less).

def add_speckle_noise(image, sigma=0.2):
    noise = np.random.normal(0, sigma, image.shape)

    image_float = image.astype(np.float32)
    noisy = image_float + image_float * noise   # I + I * n
    noisy = np.clip(noisy, 0, 255)

    return noisy.astype(np.uint8)


# ==========================================
# 4. Bilateral Filter
# ==========================================
# Idea: blur the image, but only between pixels that are close AND similar in color,
# so edges stay sharp.

def bilateral_filter(image, d=9, sigma_color=75, sigma_space=75):
    return cv2.bilateralFilter(image, d, sigma_color, sigma_space)





# ==========================================
# Test
# ==========================================

if __name__ == "__main__":

    image = np.array(Image.open("test_image.png").convert("RGB"))

    sp = add_salt_pepper_noise(image, amount=0.1)
    gauss = add_gaussian_noise(image, sigma=25)
    speckle = add_speckle_noise(image, sigma=0.2)

    Image.fromarray(sp).save("salt_pepper.png")
    Image.fromarray(gauss).save("gaussian.png")
    Image.fromarray(speckle).save("speckle.png")

    # bilateral filter on the Gaussian noisy image
    bilateral_gauss = bilateral_filter(gauss)
    Image.fromarray(bilateral_gauss).save("bilateral_gaussian.png")

    # bilateral vs median on the Salt & Pepper noisy image
    bilateral_sp = bilateral_filter(sp)
    Image.fromarray(bilateral_sp).save("bilateral_salt_pepper.png")

    # PSNR: higher = closer to the original image
    print("Gaussian noisy          :", cv2.PSNR(image, gauss))
    print("Gaussian + bilateral    :", cv2.PSNR(image, bilateral_gauss))
    print()
    print("Salt&Pepper noisy       :", cv2.PSNR(image, sp))
    print("Salt&Pepper + bilateral :", cv2.PSNR(image, bilateral_sp))