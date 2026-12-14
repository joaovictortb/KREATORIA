import { Config } from '@remotion/cli/config';
// Rendering defaults. FF_CHROME = path to a Chrome/Chromium executable (optional). FF_GL = angle | swiftshader | egl | vulkan (CPU-only machines: swiftshader).
Config.setPublicDir('public');
Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(92);
Config.setOverwriteOutput(true);
if (process.env.FF_CHROME) Config.setBrowserExecutable(process.env.FF_CHROME);
Config.setChromiumOpenGlRenderer((process.env.FF_GL as any) || 'angle');
Config.setConcurrency(Number(process.env.FF_CONCURRENCY || 2));
