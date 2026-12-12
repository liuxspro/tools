/// <reference types="astro/client" />

declare const __APP_VERSION__: string;

declare module "*?worker&url" {
  const url: string;
  export default url;
}
