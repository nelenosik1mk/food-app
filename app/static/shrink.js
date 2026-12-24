// Сервер в интернете принимает до 4,5 МБ, а фото с телефона бывает больше. Уменьшаем его прямо в браузере
async function shrinkPhotos(input) {
  const files = new DataTransfer();
  for (const file of input.files) {
    try {
      const photo = await createImageBitmap(file);
      const scale = Math.min(1, 1280 / Math.max(photo.width, photo.height));
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(photo.width * scale);
      canvas.height = Math.round(photo.height * scale);
      canvas.getContext("2d").drawImage(photo, 0, 0, canvas.width, canvas.height);
      const blob = await new Promise((done) => canvas.toBlob(done, "image/jpeg", 0.9));
      files.items.add(new File([blob], "photo.jpg", { type: "image/jpeg" }));
    } catch (problem) {
      files.items.add(file);  // браузер не открыл файл: пусть ответит сервер
    }
  }
  input.files = files.files;
}
