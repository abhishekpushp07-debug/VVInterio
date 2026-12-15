export async function decoded(blob, w, h) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d', { alpha: false, willReadFrequently: true });
  let bitmap, url;
  try {
    if (typeof createImageBitmap === 'function') bitmap = await createImageBitmap(blob);
    else {
      url = URL.createObjectURL(blob);
      bitmap = new Image();
      await new Promise((resolve, reject) => {
        bitmap.onload = resolve;
        bitmap.onerror = reject;
        bitmap.src = url;
      });
    }
    ctx.drawImage(bitmap, 0, 0, w, h);
    return ctx.getImageData(0, 0, w, h).data;
  } finally {
    if (bitmap && bitmap.close) bitmap.close();
    if (url) URL.revokeObjectURL(url);
    c.width = c.height = 1;
  }
}
