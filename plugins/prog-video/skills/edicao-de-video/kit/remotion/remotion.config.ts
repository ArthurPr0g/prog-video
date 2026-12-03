import {Config} from '@remotion/cli/config';

// Mídias tratadas (planos, stills, música) ficam em media/working
Config.setPublicDir('../../media/working');
Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(95);
Config.setChromiumOpenGlRenderer('angle');
