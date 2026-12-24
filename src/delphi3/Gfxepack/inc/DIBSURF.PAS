{ TDIBSurface }

destructor TDIBSurface.Destroy;
begin
  Clear;
  inherited Destroy;
end;

function TDIBSurface.GetBITMAPINFO: PBitmapInfo;
begin
  Result := @FInfo;
end;

function TDIBSurface.GetBITMAPINFOHEADER: PBitmapInfoHeader;
begin
  Result := @FInfo;
end;

function TDIBSurface.GetWidth: Integer;
begin
  Result := FWidth;
end;

function TDIBSurface.GetHeight: Integer;
begin
  Result := FHeight;
end;

procedure TDIBSurface.Clear;
begin
  ReallocMem(FMem, 0);
  if FPalette <> nil then
  begin
    FPalette.Free;
    FPalette := nil;
  end;
  FWidth := 0;
  FHeight := 0;
  FPitch := 0;
  if FHandle <> 0 then
  begin
    DeleteObject(FHandle);
    FHandle := 0;
  end;
end;

function TDIBSurface.UpdatePalette: HResult;
var
  I: Integer;
begin
  if (FPalette <> nil) and (FPixelFormatID = pfPAL8) then
  begin
    for I := 0 to 255 do
      with FPalette.Entries[I] do
      begin
        FInfo.bmiColors[I].rgbRed := R;
        FInfo.bmiColors[I].rgbGreen := G;
        FInfo.bmiColors[I].rgbBlue := B;
      end;
    Result := GFXE_OK;
  end
  else
    Result := GFXE_NOTSUPPORTED;
end;

function TDIBSurface.Setup(AWidth, AHeight, APixelFormatID: Integer; APalette: TGFXEPalette): HResult;
var
  DC: HDC;
  DS: TDIBSection;
begin
  Clear;
  case APixelFormatID of
    pfPAL8:
      begin
        FWidth := AWidth;
        FHeight := AHeight;
        FPixelFormatID := APixelFormatID;
        FPalette := TGFXEPalette.Create;
        FPalette.PixelFormatID := pfRGB24;
        with FInfo.bmiHeader do
        begin
          biSize := SizeOf(TBitmapInfoHeader);
          biPlanes := 1;
          biBitCount := 8;
          biCompression := BI_RGB;
          biSizeImage := 0;
          biClrUsed := 256;
          biClrImportant := 0;
          biWidth := FWidth;
          biHeight := FHeight;
        end;
        FPitch := -(FWidth + 3) and not 3;   // sic: negated before masking
        ReallocMem(FMem, Abs(FPitch * FHeight) + 7);
        FBits := Pointer((Integer(FMem) + 7) and not 7);
        Result := GFXE_OK;
      end;
    pfRGB555, pfRGB565:
      begin
        FWidth := AWidth;
        FHeight := AHeight;
        FPixelFormatID := APixelFormatID;
        with FInfo.bmiHeader do
        begin
          biSize := SizeOf(TBitmapInfoHeader);
          biPlanes := 1;
          biBitCount := 16;
          biCompression := BI_BITFIELDS;
          biSizeImage := 0;
          biClrUsed := 0;
          biClrImportant := 0;
          biXPelsPerMeter := 0;
          biYPelsPerMeter := 0;
          biWidth := FWidth;
          biHeight := FHeight;
        end;
        case FPixelFormatID of
          pfRGB565:
            begin
              Integer(FInfo.bmiColors[0]) := $F800;
              Integer(FInfo.bmiColors[1]) := $07E0;
              Integer(FInfo.bmiColors[2]) := $001F;
            end;
          pfRGB555:
            begin
              Integer(FInfo.bmiColors[0]) := $7C00;
              Integer(FInfo.bmiColors[1]) := $03E0;
              Integer(FInfo.bmiColors[2]) := $001F;
            end;
        end;
        DC := GetDC(0);
        FHandle := CreateDIBSection(DC, GetBITMAPINFO^, DIB_RGB_COLORS, FBits, 0, 0);
        if FHandle <> 0 then
        begin
          Result := GetObject(FHandle, SizeOf(DS), @DS);
          if Result <> 0 then
          begin
            FWidth := DS.dsBm.bmWidth;
            FHeight := DS.dsBm.bmHeight;
            FPitch := -((DS.dsBm.bmWidthBytes + 3) and not 3);
            Result := GFXE_OK;
          end
          else
            Result := GFXE_ERROR;
        end
        else
          Result := GFXE_ERROR;
        if Result = GFXE_ERROR then Clear;
        ReleaseDC(0, DC);
      end;
    pfRGB24:
      begin
        FWidth := AWidth;
        FHeight := AHeight;
        FPixelFormatID := APixelFormatID;
        with FInfo.bmiHeader do
        begin
          biSize := SizeOf(TBitmapInfoHeader);
          biPlanes := 1;
          biBitCount := 24;
          biCompression := BI_RGB;
          biSizeImage := 0;
          biClrUsed := 0;
          biClrImportant := 0;
          biWidth := AWidth;
          biHeight := AHeight;
        end;
        DC := GetDC(0);
        FHandle := CreateDIBSection(DC, GetBITMAPINFO^, DIB_RGB_COLORS, FBits, 0, 0);
        if FHandle <> 0 then
        begin
          Result := GetObject(FHandle, SizeOf(DS), @DS);
          if Result <> 0 then
          begin
            FWidth := DS.dsBm.bmWidth;
            FHeight := DS.dsBm.bmHeight;
            FPitch := -((DS.dsBm.bmWidthBytes + 3) and not 3);
            Result := GFXE_OK;
          end
          else
            Result := GFXE_ERROR;
        end
        else
          Result := GFXE_ERROR;
        if Result = GFXE_ERROR then Clear;
        ReleaseDC(0, DC);
      end;
  else
    Result := GFXE_NOTSUPPORTED;
  end;
end;

function TDIBSurface.Resize(AWidth, AHeight: Integer): HResult;
begin
  if (AWidth <> FWidth) or (AHeight <> FHeight) then
    Result := Setup(AWidth, AHeight, FPixelFormatID, FPalette)
  else
    Result := GFXE_OK;
end;

function TDIBSurface.Lock(var SD: TSurfaceDesc): HResult;
begin
  FillChar(SD, SizeOf(SD), 0);
  case FPixelFormatID of
    pfPAL8:
      begin
        SD.Width := FWidth;
        SD.Height := FHeight;
        SD.BitCount := 8;
        SD.PixelFormatID := pfPAL8;
        SD.ClipRect.Left := 0;
        SD.ClipRect.Right := FWidth;
        SD.ClipRect.Top := 0;
        SD.ClipRect.Bottom := FHeight;
        SD.Pitch := FPitch;
        SD.Palette := FPalette;
        SD.Data := Pointer(Abs(FHeight * FPitch) + Integer(FBits) + FPitch);
        Result := GFXE_OK;
      end;
    pfRGB555, pfRGB565:
      begin
        SD.Width := FWidth;
        SD.Height := FHeight;
        SD.PixelFormatID := FPixelFormatID;
        SD.BitCount := 16;
        SD.ClipRect.Left := 0;
        SD.ClipRect.Right := FWidth;
        SD.ClipRect.Top := 0;
        SD.ClipRect.Bottom := FHeight;
        SD.Pitch := FPitch;
        if FPixelFormatID = pfRGB565 then
        begin
          SD.RMask := $F800;
          SD.GMask := $07E0;
          SD.BMask := $001F;
        end
        else if FPixelFormatID = pfRGB555 then
        begin
          SD.RMask := $7C00;
          SD.GMask := $03E0;
          SD.BMask := $001F;
        end;
        SD.Data := Pointer(Abs(FHeight * FPitch) + Integer(FBits) + FPitch);
        Result := GFXE_OK;
      end;
    pfRGB24:
      begin
        SD.Width := FWidth;
        SD.Height := FHeight;
        SD.BitCount := 24;
        SD.PixelFormatID := pfRGB24;
        SD.ClipRect.Left := 0;
        SD.ClipRect.Right := FWidth;
        SD.ClipRect.Top := 0;
        SD.ClipRect.Bottom := FHeight;
        SD.Pitch := FPitch;
        SD.RMask := $FF0000;
        SD.GMask := $00FF00;
        SD.BMask := $0000FF;
        SD.Data := Pointer(Abs(FHeight * FPitch) + Integer(FBits) + FPitch);
        Result := GFXE_OK;
      end;
  else
    Result := GFXE_NOTSUPPORTED;
  end;
end;

function TDIBSurface.Unlock: HResult;
begin
  Result := GFXE_OK;
end;

function TDIBSurface.Cls(Color: TColor): HResult;
var
  Pixel, V, Y: Integer;
  R, G, B: Byte;
begin
  case FPixelFormatID of
    pfPAL8:
      begin
        FillChar(FBits^, Abs(FPitch * FHeight), FPalette.GetNearestColor(Color));
        Result := GFXE_OK;
      end;
    pfRGB555, pfRGB565:
      begin
        Color := ColorToRGB(Color);
        R := Color and $FF;
        G := Color shr 8 and $FF;
        B := Color shr 16 and $FF;
        case FPixelFormatID of
          pfRGB565: Pixel := (R and $F8) shl 8 + (G and $FC) shl 3 + B shr 3;
          pfRGB555: Pixel := (R and $F8) shl 7 + (G and $F8) shl 2 + B shr 3;
        else
          Pixel := 0;
        end;
        V := Pixel shl 16 + Pixel;
        FillInt(FBits^, Abs(FPitch * FHeight) shr 2, V);
        Result := GFXE_OK;
      end;
    pfRGB24:
      begin
        Color := ColorToRGB(Color);
        if Color <> 0 then
        begin
          V := (Color and $FF) shl 16 + (Color and $FF00) + (Color shr 16);
          for Y := 0 to FHeight - 1 do
            FillTrippleByte(Pointer(Abs(FPitch) * Y + Integer(FBits))^, FWidth, V);
        end
        else
        begin
          V := 0;
          FillInt(FBits^, Abs(FPitch * FHeight) shr 2, V);
        end;
        Result := GFXE_OK;
      end;
  else
    Result := GFXE_NOTSUPPORTED;
  end;
end;

function TDIBSurface.Blt(Dest: TSurface; SrcRect: PRect; X, Y: Integer): HResult;
var
  S, D: Pointer;
  DC: HDC;
  SD: TSurfaceDesc;
  R: TRect;
  DR: TRect;
begin
  if Succeeded(Dest.Lock(SD)) then
  begin
    if SrcRect = nil then
    begin
      R.Left := 0;
      R.Right := FWidth;
      R.Top := 0;
      R.Bottom := FHeight;
      SrcRect := @R;
    end;
    case FPixelFormatID of
      pfPAL8:
        begin
          S := Pointer(Abs(FHeight * FPitch) + Integer(FBits) + FPitch + SrcRect.Left + SrcRect.Top * FPitch);
          D := Pointer(Integer(SD.Data) + X + Y * SD.Pitch);
          BltRect(S, D, FPitch, SD.Pitch, SrcRect.Right - SrcRect.Left, SrcRect.Bottom - SrcRect.Top);
          Result := GFXE_OK;
        end;
      pfRGB555, pfRGB565:
        begin
          S := Pointer(Abs(FHeight * FPitch) + Integer(FBits) + FPitch + SrcRect.Left * 2 + SrcRect.Top * FPitch);
          D := Pointer(X * 2 + Integer(SD.Data) + Y * SD.Pitch);
          BltRect(S, D, FPitch, SD.Pitch, (SrcRect.Right - SrcRect.Left) * 2, SrcRect.Bottom - SrcRect.Top);
          Result := GFXE_OK;
        end;
      pfRGB24:
        begin
          S := Pointer(Abs(FHeight * FPitch) + Integer(FBits) + FPitch + SrcRect.Left * 3 + SrcRect.Top * FPitch);
          D := Pointer(X * 3 + Integer(SD.Data) + Y * SD.Pitch);
          BltRect(S, D, FPitch, SD.Pitch, (SrcRect.Right - SrcRect.Left) * 3, SrcRect.Bottom - SrcRect.Top);
          Result := GFXE_OK;
        end;
    else
      Result := GFXE_NOTSUPPORTED;
    end;
    Dest.Unlock;
  end
  else if Dest is TGDISurface then
  begin
    DC := GetDC(TGDISurface(Dest).Handle);
    DR.Left := X;
    DR.Top := Y;
    DR.Right := SrcRect.Right - SrcRect.Left + X;
    DR.Bottom := SrcRect.Bottom - SrcRect.Top + Y;
    Result := BltDC(DC, SrcRect, @DR);
    ReleaseDC(TGDISurface(Dest).Handle, DC);
  end
  else
    Result := GFXE_CANNOTLOCK;
end;

procedure TDIBSurface.SaveToBMP24(const FileName: string);
var
  SD: TSurfaceDesc;
begin
  Lock(SD);
  SaveSurfaceDescToBMP24(SD, SD.ClipRect, FileName);
  Unlock;
end;

{ TDIB08Surface }

constructor TDIB08Surface.Create(AWidth, AHeight: Integer; APalette: TGFXEPalette);
begin
  inherited Create;
  FPalette := TGFXEPalette.Create;
  FPalette.PixelFormatID := pfRGB24;
  with FInfo.bmiHeader do
  begin
    biSize := SizeOf(TBitmapInfoHeader);
    biPlanes := 1;
    biBitCount := 8;
    biCompression := BI_RGB;
    biSizeImage := 0;
    biClrUsed := 256;
    biClrImportant := 0;
  end;
  Resize(AWidth, AHeight);
  SetPalette(APalette);
end;

destructor TDIB08Surface.Destroy;
begin
  ReallocMem(FMem, 0);
  FPalette.Free;
  FPalette := nil;
  inherited Destroy;
end;

function TDIB08Surface.GetPixelFormatID: Integer;
begin
  Result := pfPAL8;
end;

function TDIB08Surface.GetWidth: Integer;
begin
  Result := FWidth;
end;

function TDIB08Surface.GetHeight: Integer;
begin
  Result := FHeight;
end;

{ Passes the address of the palette field, not the palette (original). }
function TDIB08Surface.UpdatePalette: HResult;
begin
  SetPalette(TGFXEPalette(@FPalette));
  Result := GFXE_OK;
end;

function TDIB08Surface.Blt(Dest: TSurface; SrcRect: PRect; X, Y: Integer): HResult;
var
  S, D: Pointer;
  DC: HDC;
  SD: TSurfaceDesc;
  R: TRect;
  DR: TRect;
begin
  if Succeeded(Dest.Lock(SD)) then
  begin
  if SrcRect = nil then
  begin
    R.Left := 0;
    R.Right := FWidth;
    R.Top := 0;
    R.Bottom := FHeight;
    SrcRect := @R;
  end;
  S := Pointer(Abs(FHeight * FPitch) + Integer(FBits) + FPitch + SrcRect.Left + SrcRect.Top * FPitch);
  D := Pointer(Integer(SD.Data) + X + Y * SD.Pitch);
  BltRect(S, D, FPitch, SD.Pitch, SrcRect.Right - SrcRect.Left, SrcRect.Bottom - SrcRect.Top);
    Dest.Unlock;
    Result := GFXE_OK;
  end
  else if Dest is TGDISurface then
  begin
    DC := GetDC(TGDISurface(Dest).Handle);
    DR.Left := X;
    DR.Top := Y;
    DR.Right := X + (SrcRect.Right - SrcRect.Left);
    DR.Bottom := SrcRect.Bottom - SrcRect.Top + Y;
    Result := BltDC(DC, SrcRect, @DR);
    ReleaseDC(TGDISurface(Dest).Handle, DC);
  end
  else
    Result := GFXE_CANNOTLOCK;
end;

function TDIB08Surface.BltDC(DC: HDC; SrcRect, DestRect: PRect): HResult;
var
  R: TRect;
  DR: TRect;
begin
  if SrcRect = nil then
  begin
    R.Left := 0;
    R.Top := 0;
    R.Right := FWidth;
    R.Bottom := FHeight;
    SrcRect := @R;
  end;
  if DestRect = nil then
  begin
    GetClientRect(WindowFromDC(DC), DR);
    DestRect := @DR;
  end;
  Result := StretchDIBits(DC, DestRect.Left, DestRect.Top, DestRect.Right - DestRect.Left,
    DestRect.Bottom - DestRect.Top, SrcRect.Left, FHeight - SrcRect.Bottom,
    SrcRect.Right - SrcRect.Left, SrcRect.Bottom - SrcRect.Top, FBits, PBitmapInfo(@FInfo)^,
    DIB_RGB_COLORS, SRCCOPY);
  if Result = DestRect.Bottom - DestRect.Top then
    Result := GFXE_OK
  else
    Result := GFXE_ERROR;
end;

function TDIB08Surface.Lock(var SD: TSurfaceDesc): HResult;
begin
  FillChar(SD, SizeOf(SD), 0);
  SD.Width := FWidth;
  SD.Height := FHeight;
  SD.BitCount := 8;
  SD.PixelFormatID := pfPAL8;
  SD.ClipRect.Left := 0;
  SD.ClipRect.Right := FWidth;
  SD.ClipRect.Top := 0;
  SD.ClipRect.Bottom := FHeight;
  SD.Pitch := FPitch;
  SD.Palette := FPalette;
  SD.Data := Pointer(Abs(FHeight * FPitch) + Integer(FBits) + FPitch);
  Result := GFXE_OK;
end;

function TDIB08Surface.Unlock: HResult;
begin
  Result := GFXE_OK;
end;

function TDIB08Surface.Resize(AWidth, AHeight: Integer): HResult;
begin
  if (AWidth <> FWidth) or (AHeight <> FHeight) then
  begin
    FWidth := AWidth;
    FHeight := AHeight;
    FPitch := -((FWidth + 7) and not 7);
    with FInfo.bmiHeader do
    begin
      biWidth := Abs(FPitch);
      biHeight := FHeight;
    end;
    ReallocMem(FMem, Abs(FPitch * FHeight) + 7);
    FBits := Pointer((Integer(FMem) + 7) and not 7);
    Result := GFXE_OK;
  end
  else
    Result := GFXE_OK;
end;

function TDIB08Surface.Cls(Color: TColor): HResult;
var
  Index: Integer;
begin
  Index := FPalette.GetNearestColor(Color);
  FillChar(FBits^, Abs(FPitch * FHeight), Index);
  Result := GFXE_OK;
end;

procedure TDIB08Surface.SetPalette(Palette: TGFXEPalette);
var
  I: Integer;
begin
  if Palette <> nil then
  begin
    for I := 0 to 255 do
      with Palette.Entries[I] do
      begin
        FInfo.bmiColors[I].rgbRed := R;
        FInfo.bmiColors[I].rgbGreen := G;
        FInfo.bmiColors[I].rgbBlue := B;
      end;
    if Palette <> TGFXEPalette(@FPalette) then FPalette.Assign(Palette);
  end;
end;

{ TDIB16Surface }

constructor TDIB16Surface.Create(AWidth, AHeight, APixelFormatID: Integer);
begin
  inherited Create;
  FWidth := 0;
  FHeight := 0;
  FPixelFormatID := APixelFormatID;
  with FInfo.bmiHeader do
  begin
    biSize := SizeOf(TBitmapInfoHeader);
    biPlanes := 1;
    biBitCount := 16;
    biCompression := BI_BITFIELDS;
    biSizeImage := 0;
    biClrUsed := 0;
    biClrImportant := 0;
    biXPelsPerMeter := 0;
    biYPelsPerMeter := 0;
  end;
  SetPixelFormatID(FPixelFormatID);
  Resize(AWidth, AHeight);
end;

destructor TDIB16Surface.Destroy;
begin
  Resize(0, 0);
  inherited Destroy;
end;

function TDIB16Surface.GetWidth: Integer;
begin
  Result := FWidth;
end;

function TDIB16Surface.GetHeight: Integer;
begin
  Result := FHeight;
end;

function TDIB16Surface.GetPixelFormatID: Integer;
begin
  Result := FPixelFormatID;
end;

procedure TDIB16Surface.SetPixelFormatID(Value: Integer);
begin
  if (Value = pfRGB565) or (Value = pfRGB555) then
  begin
    FPixelFormatID := Value;
    case FPixelFormatID of
      pfRGB565:
        begin
          FInfo.bmiColors[0] := $F800;
          FInfo.bmiColors[1] := $07E0;
          FInfo.bmiColors[2] := $001F;
        end;
      pfRGB555:
        begin
          FInfo.bmiColors[0] := $7C00;
          FInfo.bmiColors[1] := $03E0;
          FInfo.bmiColors[2] := $001F;
        end;
    end;
  end
  else
    raise Exception.Create('PixelFormatID not supported');
end;

function TDIB16Surface.Blt(Dest: TSurface; SrcRect: PRect; X, Y: Integer): HResult;
var
  S, D: Pointer;
  DC: HDC;
  SD: TSurfaceDesc;
  R: TRect;
  DR: TRect;
begin
  if Succeeded(Dest.Lock(SD)) then
  begin
  if SrcRect = nil then
  begin
    R.Left := 0;
    R.Right := FWidth;
    R.Top := 0;
    R.Bottom := FHeight;
    SrcRect := @R;
  end;
  S := Pointer(Abs(FHeight * FPitch) + Integer(FBits) + FPitch + SrcRect.Left * 2 + SrcRect.Top * FPitch);
  D := Pointer(Integer(SD.Data) + X * 2 + Y * SD.Pitch);
  BltRect(S, D, FPitch, SD.Pitch, (SrcRect.Right - SrcRect.Left) * 2, SrcRect.Bottom - SrcRect.Top);
    Dest.Unlock;
    Result := GFXE_OK;
  end
  else if Dest is TGDISurface then
  begin
    DC := GetDC(TGDISurface(Dest).Handle);
    DR.Left := X;
    DR.Top := Y;
    DR.Right := X + (SrcRect.Right - SrcRect.Left);
    DR.Bottom := SrcRect.Bottom - SrcRect.Top + Y;
    Result := BltDC(DC, SrcRect, @DR);
    ReleaseDC(TGDISurface(Dest).Handle, DC);
  end
  else
    Result := GFXE_CANNOTLOCK;
end;

function TDIB16Surface.BltDC(DC: HDC; SrcRect, DestRect: PRect): HResult;
var
  R: TRect;
  DR: TRect;
begin
  if SrcRect = nil then
  begin
    R.Left := 0;
    R.Top := 0;
    R.Right := FWidth;
    R.Bottom := FHeight;
    SrcRect := @R;
  end;
  if DestRect = nil then
  begin
    GetClientRect(WindowFromDC(DC), DR);
    DestRect := @DR;
  end;
  SetStretchBltMode(DC, COLORONCOLOR);
  Result := StretchDIBits(DC, DestRect.Left, DestRect.Top, DestRect.Right - DestRect.Left,
    DestRect.Bottom - DestRect.Top, SrcRect.Left, FInfo.bmiHeader.biHeight - SrcRect.Bottom,
    SrcRect.Right - SrcRect.Left, SrcRect.Bottom - SrcRect.Top, FBits, PBitmapInfo(@FInfo)^,
    DIB_RGB_COLORS, SRCCOPY);
  if Result = DestRect.Bottom - DestRect.Top then
    Result := GFXE_OK
  else
    Result := GFXE_ERROR;
end;

function TDIB16Surface.Lock(var SD: TSurfaceDesc): HResult;
begin
  FillChar(SD, SizeOf(SD), 0);
  SD.Width := FWidth;
  SD.Height := FHeight;
  SD.PixelFormatID := FPixelFormatID;
  SD.BitCount := 16;
  SD.ClipRect.Left := 0;
  SD.ClipRect.Right := FWidth;
  SD.ClipRect.Top := 0;
  SD.ClipRect.Bottom := FHeight;
  SD.Pitch := FPitch;
  if FPixelFormatID = pfRGB565 then
  begin
    SD.RMask := $F800;
    SD.GMask := $07E0;
    SD.BMask := $001F;
  end;
  if FPixelFormatID = pfRGB555 then
  begin
    SD.RMask := $7C00;
    SD.GMask := $03E0;
    SD.BMask := $001F;
  end;
  SD.Data := Pointer(Abs(FHeight * FPitch) + Integer(FBits) + FPitch);
  Result := GFXE_OK;
end;

function TDIB16Surface.Unlock: HResult;
begin
  Result := GFXE_OK;
end;

function TDIB16Surface.Cls(Color: TColor): HResult;
var
  Pixel, V: Integer;
  R, G, B: Byte;
begin
  Color := ColorToRGB(Color);
  R := Color and $FF;
  G := Color shr 8 and $FF;
  B := Color shr 16 and $FF;
  case FPixelFormatID of
    pfRGB565: Pixel := (R and $F8) shl 8 + (G and $FC) shl 3 + B shr 3;
    pfRGB555: Pixel := (R and $F8) shl 7 + (G and $F8) shl 2 + B shr 3;
  else
    Pixel := 0;
  end;
  V := Pixel shl 16 + Pixel;
  FillInt(FBits^, Abs(FPitch * FHeight) shr 2, V);
  Result := GFXE_OK;
end;

function TDIB16Surface.Resize(AWidth, AHeight: Integer): HResult;
var
  B: Boolean;
  DC: HDC;
  BI: PBitmapInfo;
  DS: TDIBSection;
begin
  if (AWidth <> FWidth) or (AHeight <> FHeight) then
  begin
    if FHandle <> 0 then
    begin
      B := DeleteObject(FHandle);
      Assert(B, 'Cannot delete GDI object');
      FHandle := 0;
    end;
    if (AWidth <> 0) and (AHeight <> 0) then
    begin
      DC := GetDC(0);
      BI := @FInfo;
      with FInfo.bmiHeader do
      begin
        biWidth := AWidth;
        biHeight := AHeight;
      end;
      FHandle := CreateDIBSection(DC, BI^, DIB_RGB_COLORS, FBits, 0, 0);
      if FHandle <> 0 then
      begin
        Result := GetObject(FHandle, SizeOf(DS), @DS);
        if Result <> 0 then
        begin
          FWidth := DS.dsBm.bmWidth;
          FHeight := DS.dsBm.bmHeight;
          FPitch := -((DS.dsBm.bmWidthBytes + 3) and not 3);
          Result := GFXE_OK;
        end
        else Result := GFXE_ERROR;
      end
      else
        Result := GFXE_ERROR;
      if Result = GFXE_ERROR then
      begin
        if FHandle <> 0 then
        begin
          B := DeleteObject(FHandle);
          Assert(B, 'Cannot delete GDI object');
          FHandle := 0;
        end;
        FWidth := 0;
        FHeight := 0;
      end;
      ReleaseDC(0, DC);
    end
    else
    begin
      FWidth := 0;
      FHeight := 0;
      FPitch := 0;
      Result := GFXE_OK;
    end;
  end
  else
    Result := GFXE_OK;
end;

{ TDIB24Surface }

constructor TDIB24Surface.Create(AWidth, AHeight: Integer);
begin
  inherited Create;
  with FInfo.bmiHeader do
  begin
    biSize := SizeOf(TBitmapInfoHeader);
    biPlanes := 1;
    biBitCount := 24;
    biCompression := BI_RGB;
    biSizeImage := 0;
    biClrUsed := 0;
    biClrImportant := 0;
  end;
  Resize(AWidth, AHeight);
end;

destructor TDIB24Surface.Destroy;
begin
  Resize(0, 0);
  inherited Destroy;
end;

function TDIB24Surface.GetWidth: Integer;
begin
  Result := FWidth;
end;

function TDIB24Surface.GetHeight: Integer;
begin
  Result := FHeight;
end;

function TDIB24Surface.GetBMPInfo: PBitmapInfoHeader;
begin
  Result := @FInfo;
end;

function TDIB24Surface.Blt(Dest: TSurface; SrcRect: PRect; X, Y: Integer): HResult;
var
  S, D: Pointer;
  DC: HDC;
  SD: TSurfaceDesc;
  R: TRect;
  DR: TRect;
begin
  if Succeeded(Dest.Lock(SD)) then
  begin
  if SrcRect = nil then
  begin
    R.Left := 0;
    R.Right := FWidth;
    R.Top := 0;
    R.Bottom := FHeight;
    SrcRect := @R;
  end;
  S := Pointer(Abs(FHeight * FPitch) + Integer(FBits) + FPitch + SrcRect.Left * 3 + SrcRect.Top * FPitch);
  D := Pointer(Integer(SD.Data) + X * 3 + Y * SD.Pitch);
  BltRect(S, D, FPitch, SD.Pitch, (SrcRect.Right - SrcRect.Left) * 3, SrcRect.Bottom - SrcRect.Top);
    Dest.Unlock;
    Result := GFXE_OK;
  end
  else if Dest is TGDISurface then
  begin
    DC := GetDC(TGDISurface(Dest).Handle);
    DR.Left := X;
    DR.Top := Y;
    DR.Right := X + (SrcRect.Right - SrcRect.Left);
    DR.Bottom := SrcRect.Bottom - SrcRect.Top + Y;
    Result := BltDC(DC, SrcRect, @DR);
    ReleaseDC(TGDISurface(Dest).Handle, DC);
  end
  else
    Result := GFXE_CANNOTLOCK;
end;

function TDIB24Surface.BltDC(DC: HDC; SrcRect, DestRect: PRect): HResult;
var
  R: TRect;
  DR: TRect;
begin
  if SrcRect = nil then
  begin
    R.Left := 0;
    R.Top := 0;
    R.Right := FWidth;
    R.Bottom := FHeight;
    SrcRect := @R;
  end;
  if DestRect = nil then
  begin
    GetClientRect(WindowFromDC(DC), DR);
    DestRect := @DR;
  end;
  Result := StretchDIBits(DC, DestRect.Left, DestRect.Top, DestRect.Right - DestRect.Left,
    DestRect.Bottom - DestRect.Top, SrcRect.Left, FInfo.bmiHeader.biHeight - SrcRect.Bottom,
    SrcRect.Right - SrcRect.Left, SrcRect.Bottom - SrcRect.Top, FBits, PBitmapInfo(@FInfo)^,
    DIB_RGB_COLORS, SRCCOPY);
  if Result = DestRect.Bottom - DestRect.Top then
    Result := GFXE_OK
  else
    Result := GFXE_ERROR;
end;

function TDIB24Surface.Cls(Color: TColor): HResult;
var
  V, Y: Integer;
begin
  Color := ColorToRGB(Color);
  if Color <> 0 then
  begin
    V := (Color and $FF) shl 16 + (Color and $FF00) + (Color shr 16);
    for Y := 0 to FHeight - 1 do
      FillTrippleByte(Pointer(Abs(FPitch) * Y + Integer(FBits))^, FWidth, V);
  end
  else
  begin
    V := 0;
    FillInt(FBits^, Abs(FPitch * FHeight) shr 2, V);
  end;
  Result := GFXE_OK;
end;

function TDIB24Surface.Lock(var SD: TSurfaceDesc): HResult;
begin
  FillChar(SD, SizeOf(SD), 0);
  SD.Width := FWidth;
  SD.Height := FHeight;
  SD.BitCount := 24;
  SD.PixelFormatID := pfRGB24;
  SD.ClipRect.Left := 0;
  SD.ClipRect.Right := FWidth;
  SD.ClipRect.Top := 0;
  SD.ClipRect.Bottom := FHeight;
  SD.Pitch := FPitch;
  SD.RMask := $FF0000;
  SD.GMask := $00FF00;
  SD.BMask := $0000FF;
  SD.Data := Pointer(Abs(FHeight * FPitch) + Integer(FBits) + FPitch);
  Result := GFXE_OK;
end;

function TDIB24Surface.Unlock: HResult;
begin
  Result := GFXE_OK;
end;

function TDIB24Surface.Resize(AWidth, AHeight: Integer): HResult;
var
  DC: HDC;
  BI: PBitmapInfo;
  DS: TDIBSection;
  Res: Integer;
begin
  if (AWidth <> FWidth) or (AHeight <> FHeight) then
  begin
    if FHandle <> 0 then
    begin
      DeleteObject(FHandle);
      FHandle := 0;
    end;
    if (AWidth <> 0) and (AHeight <> 0) then
    begin
      DC := GetDC(0);
      BI := @FInfo;
      with FInfo.bmiHeader do
      begin
        biWidth := AWidth;
        biHeight := AHeight;
      end;
      FHandle := CreateDIBSection(DC, BI^, DIB_RGB_COLORS, FBits, 0, 0);
      if FHandle <> 0 then
        if GetObject(FHandle, SizeOf(DS), @DS) <> 0 then
        begin
          FWidth := DS.dsBm.bmWidth;
          FHeight := DS.dsBm.bmHeight;
          FPitch := -((DS.dsBm.bmWidthBytes + 3) and not 3);
          Res := GFXE_OK;
        end
        else
          Res := GFXE_ERROR
      else
        Res := GFXE_ERROR;
      if Res = GFXE_ERROR then
      begin
        if FHandle <> 0 then
        begin
          DeleteObject(FHandle);
          FHandle := 0;
        end;
        FWidth := 0;
        FHeight := 0;
      end;
      ReleaseDC(0, DC);
    end
    else
    begin
      FWidth := 0;
      FHeight := 0;
      FPitch := 0;
    end;
    Result := GFXE_OK;
  end
  else
    Result := GFXE_OK;
end;

{ TDIB32Surface }

constructor TDIB32Surface.Create(AWidth, AHeight: Integer);
begin
  inherited Create;
  with FInfo.bmiHeader do
  begin
    biSize := SizeOf(TBitmapInfoHeader);
    biPlanes := 1;
    biBitCount := 32;
    biCompression := BI_RGB;
    biSizeImage := 0;
    biClrUsed := 0;
    biClrImportant := 0;
  end;
  Resize(AWidth, AHeight);
end;

destructor TDIB32Surface.Destroy;
begin
  ReallocMem(FMem, 0);
  inherited Destroy;
end;

function TDIB32Surface.GetWidth: Integer;
begin
  Result := FWidth;
end;

function TDIB32Surface.GetHeight: Integer;
begin
  Result := FHeight;
end;

function TDIB32Surface.Blt(Dest: TSurface; SrcRect: PRect; X, Y: Integer): HResult;
var
  S, D: Pointer;
  DC: HDC;
  SD: TSurfaceDesc;
  R: TRect;
  DR: TRect;
begin
  if Succeeded(Dest.Lock(SD)) then
  begin
  if SrcRect = nil then
  begin
    R.Left := 0;
    R.Right := FWidth;
    R.Top := 0;
    R.Bottom := FHeight;
    SrcRect := @R;
  end;
  S := Pointer(Abs(FHeight * FPitch) + Integer(FBits) + FPitch + SrcRect.Left * 4 + SrcRect.Top * FPitch);
  D := Pointer(Integer(SD.Data) + X * 4 + Y * SD.Pitch);
  BltRect(S, D, FPitch, SD.Pitch, (SrcRect.Right - SrcRect.Left) * 4, SrcRect.Bottom - SrcRect.Top);
    Dest.Unlock;
    Result := GFXE_OK;
  end
  else if Dest is TGDISurface then
  begin
    DC := GetDC(TGDISurface(Dest).Handle);
    DR.Left := X;
    DR.Top := Y;
    DR.Right := X + (SrcRect.Right - SrcRect.Left);
    DR.Bottom := SrcRect.Bottom - SrcRect.Top + Y;
    Result := BltDC(DC, SrcRect, @DR);
    ReleaseDC(TGDISurface(Dest).Handle, DC);
  end
  else
    Result := GFXE_CANNOTLOCK;
end;

function TDIB32Surface.BltDC(DC: HDC; SrcRect, DestRect: PRect): HResult;
var
  R: TRect;
  DR: TRect;
begin
  if SrcRect = nil then
  begin
    R.Left := 0;
    R.Top := 0;
    R.Right := FWidth;
    R.Bottom := FHeight;
    SrcRect := @R;
  end;
  if DestRect = nil then
  begin
    GetClientRect(WindowFromDC(DC), DR);
    DestRect := @DR;
  end;
  Result := StretchDIBits(DC, DestRect.Left, DestRect.Top, DestRect.Right - DestRect.Left,
    DestRect.Bottom - DestRect.Top, SrcRect.Left, FInfo.bmiHeader.biHeight - SrcRect.Bottom,
    SrcRect.Right - SrcRect.Left, SrcRect.Bottom - SrcRect.Top, FBits, PBitmapInfo(@FInfo)^,
    DIB_RGB_COLORS, SRCCOPY);
  if Result = DestRect.Bottom - DestRect.Top then
    Result := GFXE_OK
  else
    Result := GFXE_ERROR;
end;

function TDIB32Surface.Lock(var SD: TSurfaceDesc): HResult;
begin
  FillChar(SD, SizeOf(SD), 0);
  SD.Width := FWidth;
  SD.Height := FHeight;
  SD.BitCount := 32;
  SD.PixelFormatID := pfRGB32;
  SD.ClipRect.Left := 0;
  SD.ClipRect.Right := FWidth;
  SD.ClipRect.Top := 0;
  SD.ClipRect.Bottom := FHeight;
  SD.Pitch := FPitch;
  SD.RMask := $00FF0000;
  SD.GMask := $0000FF00;
  SD.BMask := $000000FF;
  SD.AMask := Integer($FF000000);
  SD.Data := Pointer(Abs(FHeight * FPitch) + Integer(FBits) + FPitch);
  Result := GFXE_OK;
end;

function TDIB32Surface.Unlock: HResult;
begin
  Result := GFXE_OK;
end;

function TDIB32Surface.Cls(Color: TColor): HResult;
var
  V: Integer;
begin
  Color := ColorToRGB(Color);
  V := (Color and $FF) shl 16 + (Color and $FF00) + (Color shr 16 and $FF);
  FillInt(FBits^, Abs(FPitch * FHeight) shr 2, V);
  Result := GFXE_OK;
end;

function TDIB32Surface.Resize(AWidth, AHeight: Integer): HResult;
begin
  if (AWidth <> FWidth) or (AHeight <> FHeight) then
  begin
    FWidth := AWidth;
    FHeight := AHeight;
    FPitch := -((FWidth * 4 + 7) and not 7);
    with FInfo.bmiHeader do
    begin
      biWidth := Abs(FPitch) shr 2;
      biHeight := FHeight;
    end;
    ReallocMem(FMem, Abs(FPitch * FHeight) + 7);
    FBits := Pointer((Integer(FMem) + 7) and not 7);
    Result := GFXE_OK;
  end
  else
    Result := GFXE_OK;
end;
