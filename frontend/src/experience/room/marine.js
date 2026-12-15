// Door midpoints use the source plan's 1300 × 1010 coordinates. Each pair
// specifies the destination point as viewed from either side of a doorway.
const doors = [
  [0,1,729.272,517.256,845.836,550.998],
  [0,7,720.785,646.703],
  [1,2,845.836,423.493],
  [1,3,561.481,408.871],
  [1,5,561.481,534.638],
  [3,4,231.521,211.53],
  [5,6,449.108,646.703]
];

export function doorways(index, rooms) {
  const [px,py,pz] = rooms[index].pos;
  return doors.filter(([a,b])=>a===index || b===index).map(([a,b,x,y,xx=x,yy=y])=>({
    destination:rooms[index===a ? b : a],
    dx:(index===a ? x : xx)-px,
    dy:(index===a ? y : yy)-py,
    dz:(1.22-pz)/0.00978
  }));
}

