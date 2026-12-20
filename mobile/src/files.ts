import * as FileSystem from "expo-file-system/legacy";
import * as ImagePicker from "expo-image-picker";
import * as Sharing from "expo-sharing";
import { Alert, Linking, Platform } from "react-native";

import { ApiError, authHeaders, BASE, OFFLINE } from "@/src/api";
import type { LocalFile } from "@/src/utils/upload";

// Staff files (/cus/docs/.../file, selection PDFs) need the session: web opens a blob, the phone
// downloads to the app cache with the Bearer header and hands it to the system viewer/share sheet.
export async function openFile(path: string, name: string) {
  const url = `${BASE}/api${path}`;
  if (Platform.OS === "web") {
    let r: Response;
    try { r = await fetch(url, { headers: authHeaders() }); } catch { throw new ApiError(0, OFFLINE, { offline: true }); }
    if (!r.ok) throw new ApiError(r.status, "Could not open the file");
    window.open(URL.createObjectURL(await r.blob()), "_blank", "noopener");
    return;
  }
  const dest = `${FileSystem.cacheDirectory}${Date.now()}-${name.replace(/[^\w.-]/g, "_")}`;
  let r: FileSystem.FileSystemDownloadResult;
  try { r = await FileSystem.downloadAsync(url, dest, { headers: authHeaders() }); } catch { throw new ApiError(0, OFFLINE, { offline: true }); }
  if (r.status >= 400) throw new ApiError(r.status, "Could not open the file");
  await Sharing.shareAsync(r.uri);
}

const asFile = (a: ImagePicker.ImagePickerAsset, i: number): LocalFile => ({
  uri: a.uri, mimeType: a.mimeType || "image/jpeg", name: a.fileName || `site-photo-${Date.now()}-${i}.jpg`,
});

export async function pickPhotos(source: "camera" | "gallery", onGallery: () => void): Promise<LocalFile[]> {
  return (await pickAssets(source, onGallery)).map(asFile);
}

// REQ-1176 / REQ-1521: camera refused → say how to allow it and offer the gallery instead
export async function pickAssets(source: "camera" | "gallery", onGallery: () => void): Promise<ImagePicker.ImagePickerAsset[]> {
  if (source === "camera") {
    const p = await ImagePicker.requestCameraPermissionsAsync();
    if (!p.granted) {
      const how = Platform.OS === "ios" ? "Settings → VV Studio → Camera" : "Settings → Apps → VV Studio → Permissions → Camera";
      if (Platform.OS === "web") { onGallery(); return []; }
      Alert.alert("Camera is off for VV Studio", `To take site photos, allow the camera in ${how}. You can add photos from the gallery now.`, [
        { text: "Use gallery", onPress: onGallery },
        { text: "Open settings", onPress: () => Linking.openSettings() },
        { text: "Not now", style: "cancel" },
      ]);
      return [];
    }
    const r = await ImagePicker.launchCameraAsync({ mediaTypes: ["images"], quality: 0.9 });
    return r.canceled ? [] : r.assets;
  }
  const r = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ["images"], quality: 0.9, allowsMultipleSelection: true, selectionLimit: 20 });
  return r.canceled ? [] : r.assets;
}

// BOOK2 / VVC2: a PDF through the system share sheet (phone) or a download (web preview)
export async function sharePdf(path: string, name: string) {
  const url = `${BASE}/api${path}`;
  const fname = `${name.replace(/[^\w .-]/g, "_")}.pdf`;
  if (Platform.OS === "web") {
    let r: Response;
    try { r = await fetch(url, { headers: authHeaders() }); } catch { throw new ApiError(0, OFFLINE, { offline: true }); }
    if (!r.ok) throw new ApiError(r.status, "Couldn't build the book — try again");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await r.blob()); a.download = fname; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    return;
  }
  const dest = `${FileSystem.cacheDirectory}${Date.now()}-${fname.replace(/ /g, "_")}`;
  let r: FileSystem.FileSystemDownloadResult;
  try { r = await FileSystem.downloadAsync(url, dest, { headers: authHeaders() }); } catch { throw new ApiError(0, OFFLINE, { offline: true }); }
  if (r.status >= 400) throw new ApiError(r.status, "Couldn't build the book — try again");
  await Sharing.shareAsync(r.uri, { mimeType: "application/pdf", dialogTitle: name, UTI: "com.adobe.pdf" });
}
