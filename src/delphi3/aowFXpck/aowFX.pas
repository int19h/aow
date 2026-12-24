unit aowFX;

{ The aowFX unit of aowFXpck.dpl: point paths for the game's spell and world effects (TXYZList
  of TXYZ points: lines, arcs, swarms, lightning bolts) and the declarations of a particle
  system that has no code of its own, written for the original compiler (Delphi 3.02) and
  compared function by function with the shipped module (tools/match.py). Declarations follow
  the original instance layouts (data/classes.json, data/rtti/aowFXpck.dpl.txt).

  The path routines append new TXYZ points to List (passed by reference, the caller owns it):
  MakeLinePath Steps points from (X1, Y1) to (X2, Y2); MakeArcPathXY the same with Z following a
  half sine wave of the given height; MakeArcPath a ballistic arc (Z rises with VZ and falls with
  Gravity); MakeSwarmPath a closed loop around (X, Y); MakeLightningPath a zigzag of line pieces
  from (X1, Y1) to (X2, Y2), the last point marked with Z = 1; ScatterPath jitters the inner
  points of a path by one pixel. AoWEPACK's TWorldFXHS keeps such a list (+$20 FXYZList).

  The package requires Ilpack and Gfxepack, and its init table lists ImageLib right after the
  units of Classes (so the original uses clause probably named ImageLib), but nothing of either
  package is used here. The unit was compiled with the default switches. }

interface

uses
  Classes, ImageLib, GFXE, Math;

type THashFit = record end;
  TCircleDir = (dirClockwise, dirCounter);

  { aowFX.TXYZ (instance size 16): one point, +4 X, +8 Y, +$C Z. }
  TXYZ = class(TObject)
  public
    X: Integer;
    Y: Integer;
    Z: Integer;
  end;

  { aowFX.TXYZList (instance size 8): +4 FList, the owned points. }
  TXYZList = class(TObject)
  private
    FList: TList;
    function GetXYZ(Index: Integer): TXYZ;
    function GetCount: Integer;
  public
    constructor Create;
    destructor Destroy; override;
    procedure Clear;
    procedure Add(XYZ: TXYZ);
    procedure Delete(Index: Integer);
    property XYZ[Index: Integer]: TXYZ read GetXYZ; default;
    property Count: Integer read GetCount;
  end;

  { aowFX.TfxParticleObject (instance size 44): no method of the package touches its fields, so
    only their size (+4..+$2B) is known. }
  TfxParticleObject = class(TObject)
  private
    FData: array[0..9] of Integer;
  private FHashFit_h6NMPVNMP: THashFit; public property HashFit: THashFit read FHashFit_h6NMPVNMP; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { aowFX.TfxParticle (instance size 44), no fields of its own. }
  TfxParticle = class(TfxParticleObject)
  end;

  { aowFX.TfxParticleEffect (instance size 44), no fields of its own. }
  TfxParticleEffect = class(TfxParticleObject)
  end;

  { aowFX.TfxParticleSystem (instance size 52): +$2C FParticles, +$30 FEffects (never created by
    this unit). }
  TfxParticleSystem = class(TfxParticleObject)
  private
    FParticles: TList;
    FEffects: TList;
  public
    function GetParticle(Index: Integer): TfxParticle;
    function GetEffect(Index: Integer): TfxParticleEffect;
    property Particles[Index: Integer]: TfxParticle read GetParticle;
    property Effects[Index: Integer]: TfxParticleEffect read GetEffect;
  private FHashFit_h7RRTNZOV: THashFit; public property HashFit: THashFit read FHashFit_h7RRTNZOV; end; { Name suffix fitted to the export hash: the original declaration is not known. }

procedure ScatterPath(var List: TXYZList);
procedure MakeLinePath(StartX, StartY, EndX, EndY, Steps: Integer; var List: TXYZList);
procedure MakeSwarmPath(Step, Radius, Phase, Angle, X, Y: Integer; Direction: TCircleDir;
  var List: TXYZList);
procedure MakeLightningPath(StartX, StartY, EndX, EndY: Integer; var List: TXYZList);
procedure MakeArcPath(X, Y, Angle: Integer; var Z, Speed, VZ, Gravity: Single;
  var List: TXYZList);
procedure MakeArcPathXY(StartX, StartY, EndX, EndY, StepSize, Height: SmallInt; var List: TXYZList);

implementation

{ TXYZList }

constructor TXYZList.Create;
begin
  FList := TList.Create;
end;

destructor TXYZList.Destroy;
var
  I: Integer;
begin
  for I := 0 to FList.Count - 1 do
    GetXYZ(I).Free;
  FList.Free;
  inherited Destroy;
end;

procedure TXYZList.Clear;
var
  I: Integer;
begin
  for I := 0 to FList.Count - 1 do
    GetXYZ(I).Free;
  FList.Clear;
end;

procedure TXYZList.Add(XYZ: TXYZ);
begin
  FList.Add(XYZ);
end;

procedure TXYZList.Delete(Index: Integer);
begin
  TXYZ(FList[Index]).Free;
  FList.Delete(Index);
end;

function TXYZList.GetXYZ(Index: Integer): TXYZ;
begin
  if (Index >= 0) and (Index < FList.Count) then
    Result := TXYZ(FList[Index])
  else
    Result := nil;
end;

function TXYZList.GetCount: Integer;
begin
  Result := FList.Count;
end;

{ TfxParticleSystem }

function TfxParticleSystem.GetParticle(Index: Integer): TfxParticle;
var
  P: Pointer;
begin
  P := FParticles[Index];
  Result := TfxParticle(P);
end;

function TfxParticleSystem.GetEffect(Index: Integer): TfxParticleEffect;
var
  P: Pointer;
begin
  P := FEffects[Index];
  Result := TfxParticleEffect(P);
end;

{ paths }

procedure ScatterPath(var List: TXYZList);
var
  I, JitterX, JitterY, DX, DY: Integer;
  Point: TXYZ;
begin
  DX := 0;
  DY := 0;
  for I := 1 to List.Count - 2 do
  begin
    Point := List[I];
    JitterX := Random(3);
    JitterY := Random(3);
    if JitterX - DX > 1 then
      JitterX := DX + 1;
    if DX - JitterX > 1 then
      JitterX := DX - 1;
    if JitterY - DY > 1 then
      JitterY := DY + 1;
    if DY - JitterY > 1 then
      JitterY := DY - 1;
    Point.X := Point.X + JitterX - 1;
    Point.Y := Point.Y + JitterY - 1;
    DX := JitterX;
    DY := JitterY;
  end;
end;

procedure MakeLinePath(StartX, StartY, EndX, EndY, Steps: Integer; var List: TXYZList);
var
  I: Integer;
  Point: TXYZ;
begin
  if Steps < 2 then
    Steps := 2;
  for I := 0 to Steps - 1 do
  begin
    Point := TXYZ.Create;
    List.Add(Point);
    Point.X := StartX + (EndX - StartX) * I div (Steps - 1);
    Point.Y := StartY + (EndY - StartY) * I div (Steps - 1);
  end;
end;

procedure MakeSwarmPath(Step, Radius, Phase, Angle, X, Y: Integer; Direction: TCircleDir;
  var List: TXYZList);
var
  Total, PhaseAngle: Integer;
  Rad, PointRadius: Single;
  Point: TXYZ;
begin
  Total := 0;
  repeat
    Rad := Angle * Pi / 180;
    PhaseAngle := (Phase + Angle) mod 180;
    case PhaseAngle of
      0..89: PointRadius := Sqr(PhaseAngle / 90) * Radius + Radius;
    else
      PointRadius := Sqr((180 - PhaseAngle) / 90) * Radius + Radius;
    end;
    Point := TXYZ.Create;
    Point.X := Round(Sin(Rad) * PointRadius) + X;
    Point.Y := Round(Cos(Rad) * PointRadius) + Y;
    List.Add(Point);
    case Direction of
      dirClockwise:
        begin
          Angle := Angle + Step;
          if Angle >= 360 then
            Angle := Angle - 360;
        end;
      dirCounter:
        begin
          Angle := Angle - Step;
          { sic: tests 360 instead of 0, so the angle is never wrapped back }
          if Angle < 360 then
            Angle := Angle + 360;
        end;
    end;
    Total := Total + Step;
  until Total >= 360;
end;

{ The direction of the line from (X1, Y1) to (X2, Y2) in radians, pointing backwards (the
  lightning path subtracts it). }
function GetAngle(StartX, StartY, EndX, EndY: Integer): Single;
begin
  if StartX = EndX then
    Result := Pi / 2
  else
    Result := ArcTan((EndY - StartY) / (EndX - StartX));
  if EndX > StartX then
    Result := Result + Pi
  else if (StartY < EndY) and (EndX = StartX) then
    Result := Result + Pi;
end;

procedure MakeLightningPath(StartX, StartY, EndX, EndY: Integer; var List: TXYZList);
var
  NX, NY, PreviousX, PreviousY, Len: Integer;
  Angle, SegmentAngle: Single;
  Dist, SegmentLength: Integer;
begin
  PreviousX := StartX;
  PreviousY := StartY;
  Angle := GetAngle(StartX, StartY, EndX, EndY);
  SegmentAngle := Angle;
  Len := Round(Sqrt(Sqr(EndX - StartX) + Sqr(EndY - StartY)));
  Dist := 0;
  SegmentLength := Random(15) + 5;
  while Dist + SegmentLength < Len do
  begin
    if SegmentAngle > Angle then
      SegmentAngle := Angle - DegToRad(Random(40) + 40)
    else
      SegmentAngle := Angle + DegToRad(Random(40) + 40);
    NX := StartX - Round(Cos(Angle) * Dist) - Round(Cos(SegmentAngle) * SegmentLength);
    NY := StartY - Round(Sin(Angle) * Dist) - Round(Sin(SegmentAngle) * SegmentLength);
    MakeLinePath(PreviousX, PreviousY, NX, NY, SegmentLength, List);
    PreviousX := NX;
    PreviousY := NY;
    SegmentLength := Abs(Round(Cos(SegmentAngle - Angle) * SegmentLength));
    Dist := Dist + SegmentLength;
    SegmentLength := Random(15) + 5;
  end;
  MakeLinePath(PreviousX, PreviousY, EndX, EndY, Len - Dist, List);
  List[List.Count - 1].Z := 1;
end;

{ sic: Angle is used as radians (Cos(Angle)), but the game passes degrees (Random(360)). }
procedure MakeArcPath(X, Y, Angle: Integer; var Z, Speed, VZ, Gravity: Single;
  var List: TXYZList);
var
  FX, FY, DX, DY: Single;
  Point: TXYZ;
begin
  FX := X;
  FY := Y;
  DX := Cos(Angle) * Speed;
  DY := Sin(Angle) * Speed;
  if Gravity > 0 then
    while Z >= 0 do
    begin
      Point := TXYZ.Create;
      Point.X := Round(FX);
      Point.Y := Round(FY);
      Point.Z := Round(Z);
      List.Add(Point);
      FX := FX + DX;
      FY := FY + DY;
      VZ := VZ - Gravity;
      Z := Z + VZ;
    end;
end;

procedure MakeArcPathXY(StartX, StartY, EndX, EndY, StepSize, Height: SmallInt; var List: TXYZList);
var
  I, Steps, DX, DY: Integer;
  Point: TXYZ;
begin
  I := 0;
  DX := Abs(EndX - StartX);
  DY := Abs(EndY - StartY);
  Steps := (DX + DY) div StepSize;
  if Steps < 2 then
    Steps := 2;
  while I <= Steps do
  begin
    Point := TXYZ.Create;
    List.Add(Point);
    Point.X := StartX + (EndX - StartX) * I div Steps;
    Point.Y := StartY + (EndY - StartY) * I div Steps;
    Point.Z := Round(Sin(I * Pi / Steps) * Height);
    Inc(I);
  end;
end;

end.
