import { Composition, registerRoot } from "remotion";
import { Paper } from "./Paper";
import scene from "./scene.json";

const Root = () => (
  <Composition
    id="Paper"
    component={Paper}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={Math.ceil(scene.total * 30)}
  />
);

registerRoot(Root);
