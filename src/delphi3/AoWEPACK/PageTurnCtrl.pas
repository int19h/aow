unit PageTurnCtrl;

{ Draft declarations of PageTurnCtrl, from AoWEPACK.dpl.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  All page-turn geometry and rendering bodies are recovered. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, GFXE, ImageLib, Sound, NetworkE, HSEngine, IsoHex, ILTer, Terrain, Hexagon, Road, BorderHx;

type THashFit = record end;
  TPageTurnControl = class;
  TPageTurnMode = (ptmLeft, ptmRight, ptmOpen, ptmClose);


  { TPageTurnControl (instance size 2228, VMT 55809D40) }
  TPageTurnControl = class(TObject)
  public
    FScale: Single; { +$04 }
    FShade: Single; { +$08 }
    FHalfWidth: Single; { +$0C }
    FSpeed: Integer; { +$10 }
    FMode: TPageTurnMode; { +$14 }
    FReserved15: array[0..2] of Byte;
    FWidth: Integer; { +$18 }
    FHeight: Integer; { +$1C }
    FSource1: TSurfaceDesc; { +$20 }
    FSourceX1, FSourceY1: Integer; { +$5C, +$60 }
    FSource2: TSurfaceDesc; { +$64 }
    FSourceX2, FSourceY2: Integer; { +$A0, +$A4 }
    FInvCos: array[0..511] of Single; { +$A8 }
    FRadius: Single; { +$8A8 }
    FShadow: Single; { +$8AC }
    FPosition: Integer; { +$8B0 }
    constructor Create;
    procedure SetPageDimensions(Width, Height: Integer);
    function GetInvCos(Value: Single): Single;
    procedure GenerateInvCosTable;
    procedure BltVerticalScanLine(SourceX, DestX, DestY: Integer; const Dest: TSurfaceDesc; Top, Bottom: Integer);
    procedure Start(Mode: TPageTurnMode);
    function UpdateScene: Boolean;
    procedure RenderLeftRightScene(X, Y: Integer; const Dest: TSurfaceDesc);
    procedure RenderOpenCloseScene(X, Y: Integer; const Dest: TSurfaceDesc);
    function RenderScene(X, Y: Integer; const Dest: TSurfaceDesc; X1, Y1: Integer; const Source1: TSurfaceDesc; X2, Y2: Integer; const Source2: TSurfaceDesc): TRect;
  private FHashFit_h1PKJOQJL: THashFit; public property HashFit: THashFit read FHashFit_h1PKJOQJL; end; { Name suffix fitted to the export hash: the original declaration is not known. }


implementation const AngleStep: Extended = 0.00001;

constructor TPageTurnControl.Create;
begin
  inherited Create;
  FScale := 0.5;
  FSpeed := 2;
  FShade := 2.0;
  GenerateInvCosTable;
end;

procedure TPageTurnControl.SetPageDimensions(Width, Height: Integer);
begin
  FWidth := Width;
  FHeight := Height;
  FHalfWidth := FWidth shr 1;
end;

















function TPageTurnControl.GetInvCos(Value: Single): Single;
begin
  Assert((Value >= -1.0) and (Value <= 1.0));
  if Value >= 0 then Result := FInvCos[Round(Value * 511)]
  else Result := Pi - FInvCos[Round(-Value * 511)];
end;

procedure TPageTurnControl.GenerateInvCosTable;
var
  CosValue, Angle, Target: Single;
  I: Integer;
begin
  Angle := 0;
  I := 511;
  while Angle < Pi / 2 do
  begin
    CosValue := Cos(Angle);
    Target := I / 511;
    if CosValue - Target > 0 then FInvCos[I] := Angle
    else Dec(I);
    Angle := Angle + AngleStep;
  end;
end;
procedure BltColumn(Source: Pointer; SourcePitch: Integer; Dest: Pointer; DestPitch, Height: Integer); pascal; forward;
procedure TPageTurnControl.BltVerticalScanLine(SourceX, DestX, DestY: Integer; const Dest: TSurfaceDesc; Top, Bottom: Integer);
var SourceY, Height, Y: Integer; SourceP, DestP: Pointer; SourcePitch: Integer;
begin
  if (Dest.ClipRect.Left <= DestX) and (DestX < Dest.ClipRect.Right) then
  begin
    SourceY := Top;
    Y := DestY + Top;
    Height := Bottom - Top;
    if Y < Dest.ClipRect.Top then
    begin
      Dec(Height, Dest.ClipRect.Top - Y);
      Inc(SourceY, Dest.ClipRect.Top - Y);
      Y := Dest.ClipRect.Top;
    end;
    if Height + Y > Dest.ClipRect.Bottom then Dec(Height, Height + Y - Dest.ClipRect.Bottom);
    if Height > 0 then
    begin
      if SourceX < FWidth * 2 then
      begin
        SourceP := Pointer(Integer(FSource1.Data) + (FSourceX1 + SourceX) * 2 + (FSourceY1 + SourceY) * FSource1.Pitch);
        SourcePitch := FSource1.Pitch;
      end else
      begin
        SourceP := Pointer(Integer(FSource2.Data) + (SourceX - FWidth * 2 + FSourceX2) * 2 + (FSourceY2 + SourceY) * FSource2.Pitch);
        SourcePitch := FSource2.Pitch;
      end;
      DestP := Pointer(Integer(Dest.Data) + DestX * 2 + Dest.Pitch * Y);
      BltColumn(SourceP, SourcePitch, DestP, Dest.Pitch, Height);
    end;
  end;
end;

procedure TPageTurnControl.Start(Mode: TPageTurnMode);
begin
  FMode := Mode;
  case FMode of
    ptmLeft:
      begin FRadius := FHalfWidth; FShadow := FRadius * 0.5; FPosition := FWidth; end;
    ptmRight:
      begin FRadius := 1; FShadow := FRadius * 0.5; FPosition := 0; end;
    ptmOpen: FPosition := 0;
    ptmClose: FPosition := 180;
  end;
end;

function TPageTurnControl.UpdateScene: Boolean;
begin
  case FMode of
    ptmLeft:
      begin
        FShade := 3.5;
        if FPosition > 0 then
        begin
          Dec(FPosition, FSpeed);
          if FPosition < 0 then FPosition := 0;
        end
        else if FRadius > 0 then
        begin
          FRadius := FRadius - FSpeed * 1.25 * 2 / Pi;
          if FRadius < 1 then FRadius := 0;
          FShadow := FRadius * 0.5;
        end;
        Result := FRadius >= 1;
      end;
    ptmRight:
      begin
        FShade := 2.0;
        if FRadius < FHalfWidth then
        begin
          FRadius := FRadius + FSpeed * 1.5 * 2 / Pi;
          if FRadius > FHalfWidth then FRadius := FHalfWidth;
          FShadow := FRadius * 0.5;
        end
        else
        begin
          Inc(FPosition, FSpeed);
          if FPosition > FWidth then FPosition := FWidth;
        end;
        Result := FPosition < FWidth;
      end;
    ptmOpen:
      begin
        Inc(FPosition, FSpeed);
        if FPosition > 180 then FPosition := 180;
        Result := FPosition < 180;
      end;
    ptmClose:
      begin
        Dec(FPosition, FSpeed);
        if FPosition < 0 then FPosition := 0;
        Result := FPosition > 0;
      end;
  else Result := False;
  end;
end;

procedure TPageTurnControl.RenderLeftRightScene(X, Y: Integer; const Dest: TSurfaceDesc);
var
  OriginalLength, Offset, BaseX, Span: Integer;
  Step, Angle, CosValue, Height, Width, RadiusFactor: Single;
  ArcLength, SourceBase, Limit: Integer;
  R: TRect;
  SourceOffset, I: Integer;
begin
  if FRadius >= 1.0 then
  begin
    Height := FShadow * FScale;
    Width := FRadius * FScale;
    R.Left := FSourceX1;
    R.Top := FSourceY1;
    R.Right := FSourceX1 + FWidth + FPosition;
    R.Bottom := FSourceY1 + FHeight;
    BltSDRectClipped(FSource1, R, Dest, X, Y);
    R.Left := FSourceX2 + FWidth + FPosition;
    R.Top := FSourceY2;
    R.Right := FWidth * 2 + FSourceX2;
    R.Bottom := FSourceY2 + FHeight;
    BltSDRectClipped(FSource2, R, Dest, X + FWidth + FPosition, Y);
    OriginalLength := Round(Pi * FRadius * 0.25);
    ArcLength := Round(Pi * FRadius * 0.25);
    SourceBase := FWidth + FPosition;
    RadiusFactor := (2 / Pi) * ArcLength;
    BaseX := X + FWidth + FPosition;
    Span := Round(FShadow);
    Limit := FWidth - FPosition;
    Step := 1 / FShadow;
    CosValue := 0;
    SourceOffset := 0;
    I := 0;
    while (SourceOffset < Limit) and (I < Span) do
    begin
      Angle := GetInvCos(CosValue);
      SourceOffset := ArcLength - Round(RadiusFactor * Angle);
      Offset := Round(Height - Sin(Angle) * Height);
      if SourceOffset < Limit then
        if ArcLength - SourceOffset + ArcLength < Limit then
          BltVerticalScanLine(SourceBase + SourceOffset, X + FWidth + FPosition + I,
            Y - Offset, Dest, FHeight - Round(Width), FHeight)
        else
          BltVerticalScanLine(SourceBase + SourceOffset, BaseX + I, Y - Offset, Dest, 0, FHeight);
      CosValue := CosValue + Step;
      Inc(I);
    end;
    ArcLength := Round(Pi * FRadius * 0.25);
    SourceBase := FWidth * 3 - FPosition - ArcLength;
    RadiusFactor := (2 / Pi) * ArcLength;
    BaseX := X + FWidth + FPosition;
    Span := Round(FShadow);
    I := Span;
    CosValue := 1;
    Limit := FWidth * 2 - SourceBase;
    while (SourceOffset >= Limit) and (I >= 0) do
    begin
      Angle := GetInvCos(CosValue);
      SourceOffset := -Round(RadiusFactor * Angle);
      Offset := Round(Sin(Angle) * Height + Height);
      if SourceOffset >= Limit then
        BltVerticalScanLine(SourceBase + SourceOffset, BaseX + I, Y - Offset, Dest, 0, FHeight);
      CosValue := CosValue - Step;
      Dec(I);
    end;
    ArcLength := Round(Pi * FRadius * 0.25 * FShade);
    SourceBase := FWidth * 3 - FPosition - OriginalLength * 2 - ArcLength;
    Span := Round(FShadow * FShade);
    BaseX := X + FWidth + FPosition - Span;
    Height := FShadow * FScale * 3.4142;
    Width := FRadius * FScale * 0.707;
    Limit := FWidth * 2 - SourceBase;
    SourceOffset := Round(ArcLength);
    I := Span;
    CosValue := 0;
    Step := 0.707 / (FShadow * FShade);
    if Step > 1.0 then Step := 1.0;
    while (SourceOffset >= Limit) and (I >= 0) do
    begin
      Angle := GetInvCos(CosValue);
      SourceOffset := Round(ArcLength * (Angle - Pi / 4) * (4 / Pi));
      Offset := Round(Sin(Angle) * Height - Width);
      if SourceOffset >= Limit then
        BltVerticalScanLine(SourceBase + SourceOffset, BaseX + I, Y - Offset, Dest, 0, FHeight);
      CosValue := CosValue + Step;
      Dec(I);
    end;
    BaseX := X + FWidth + FPosition - Span * 2;
    SourceOffset := 0;
    I := Span;
    while (SourceOffset >= Limit) and (I >= 0) and (CosValue > 0) do
    begin
      CosValue := CosValue - Step;
      Angle := GetInvCos(CosValue);
      SourceOffset := -Round(ArcLength * (4 / Pi) * (Angle - Pi / 4));
      Offset := Round((1 - Sin(Angle)) * Height);
      if SourceOffset >= Limit then
        BltVerticalScanLine(SourceBase + SourceOffset, BaseX + I, Y - Offset, Dest, 0, FHeight);
      Dec(I);
    end;
    R.Left := FSourceX2;
    R.Top := FSourceY2;
    R.Right := FSourceX2 + FWidth - FPosition - Round(OriginalLength * (2 * FShade + 2));
    R.Bottom := FSourceY2 + FHeight;
    if R.Right > R.Left then
      BltSDRectClipped(FSource2, R, Dest, BaseX - (R.Right - R.Left), Y);
  end;
end;

procedure TPageTurnControl.RenderOpenCloseScene(X, Y: Integer; const Dest: TSurfaceDesc);
var BaseX, Height, Width: Integer; Step, SourceX: Single; Offset: Integer; R: TRect; I, PageWidth: Integer;
begin
  R.Left := FSourceX2 + FWidth;
  R.Top := FSourceY2;
  R.Right := FSourceX2 + FWidth * 2;
  R.Bottom := FSourceY2 + FHeight;
  BltSDRectClipped(FSource2, R, Dest, X + FWidth, Y);
  Height := Round(Sin(FPosition * Pi / 180) * FWidth);
  Width := Round(Cos(FPosition * Pi / 180) * FWidth);
  if Width > 0 then
  begin
    Step := FWidth / Width;
    BaseX := X + FWidth;
    PageWidth := FWidth;
    SourceX := PageWidth;
    for I := 0 to Width - 1 do
    begin
      Offset := Round(I / Width * Height * FScale);
      BltVerticalScanLine(Round(SourceX), BaseX + I, Y - Offset, Dest, 0, FHeight);
      SourceX := SourceX + Step;
    end;
  end else if Width < 0 then
  begin
    Width := -Width;
    Step := FWidth / Width;
    BaseX := X + FWidth;
    SourceX := FWidth * 3;
    for I := 0 to Width - 1 do
    begin
      Offset := Round(I / Width * Height * FScale);
      BltVerticalScanLine(Round(SourceX), BaseX - I, Y - Offset, Dest, 0, FHeight);
      SourceX := SourceX - Step;
    end;
  end;
end;

function TPageTurnControl.RenderScene(X, Y: Integer; const Dest: TSurfaceDesc; X1, Y1: Integer; const Source1: TSurfaceDesc; X2, Y2: Integer; const Source2: TSurfaceDesc): TRect;
begin
  case FMode of
    ptmLeft:
      begin
        FSource1 := Source1; FSourceX1 := X1; FSourceY1 := Y1;
        FSource2 := Source2; FSourceX2 := X2; FSourceY2 := Y2;
        RenderLeftRightScene(X, Y, Dest);
        Result.Left := X; Result.Right := X + FWidth * 2;
        Result.Top := Y - (Round(FScale * FRadius) + 1);
        Result.Bottom := Y + FHeight;
      end;
    ptmRight:
      begin
        FSource1 := Source2; FSourceX1 := X2; FSourceY1 := Y2;
        FSource2 := Source1; FSourceX2 := X1; FSourceY2 := Y1;
        RenderLeftRightScene(X, Y, Dest);
        Result.Left := X; Result.Right := X + FWidth * 2;
        Result.Top := Y - (Round(FScale * FRadius) + 1);
        Result.Bottom := Y + FHeight;
      end;
    ptmOpen:
      begin
        FSource1 := Source1; FSourceX1 := X1; FSourceY1 := Y1;
        FSource2 := Source2; FSourceX2 := X2; FSourceY2 := Y2;
        RenderOpenCloseScene(X, Y, Dest);
        Result.Left := X; Result.Right := X + FWidth * 2;
        Result.Top := Y - Round(Sin(FPosition * Pi / 180) * FScale * FWidth + 1);
        Result.Bottom := Y + FHeight;
      end;
    ptmClose:
      begin
        FSource1 := Source2; FSourceX1 := X2; FSourceY1 := Y2;
        FSource2 := Source1; FSourceX2 := X1; FSourceY2 := Y1;
        RenderOpenCloseScene(X, Y, Dest);
        Result.Left := X; Result.Right := X + FWidth * 2;
        Result.Top := Y - Round(Sin(FPosition * Pi / 180) * FScale * FWidth + 1);
        Result.Bottom := Y + FHeight;
      end;
  end;
end;

procedure BltColumn(Source: Pointer; SourcePitch: Integer; Dest: Pointer; DestPitch, Height: Integer); pascal;
var
  SaveESP: Integer;
asm
        push    ebx
        push    esi
        push    edi
        mov     SaveESP, esp
        mov     esi, Source
        mov     edi, Dest
        mov     esp, Height
        shr     esp, 1
        je      @@last
        mov     ebx, SourcePitch
        mov     ecx, DestPitch
@@loop:
        mov     ax, [esi]
        mov     dx, [esi+ebx]
        lea     esi, [esi+ebx*2]
        mov     [edi], ax
        mov     [edi+ecx], dx
        lea     edi, [edi+ecx*2]
        dec     esp
        nop
        jne     @@loop
        mov     ecx, Height
        and     ecx, 1
        je      @@done
@@last:
        mov     ax, [esi]
        mov     [edi], ax
@@done:
        mov     esp, SaveESP
        pop     edi
        pop     esi
        pop     ebx
end;


initialization
finalization

end.
