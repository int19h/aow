{ TDDrawSurface (inc\DDSurf.PAS in the original) }

function TDDrawSurface.CreateSurface(AWidth, AHeight, APixelFormatID: Integer; AFlags: TDDSCreationFlags): HResult;
var
  DDSD: TDDSurfaceDesc;
  S: IDirectDrawSurface;
begin
  Result := DD_OK;
  if FSurface <> nil then FSurface := nil;
  FWidth := AWidth;
  FHeight := AHeight;
  FPixelFormatID := APixelFormatID;
  if not (cfVideoMemory in AFlags) then AFlags := AFlags + [cfSystemMemory];
  FCreationFlags := AFlags;
  FillChar(DDSD, SizeOf(DDSD), 0);
  DDSD.dwSize := SizeOf(DDSD);
  DDSD.dwWidth := AWidth;
  DDSD.dwHeight := AHeight;
  DDSD.dwFlags := DDSD_CAPS or DDSD_HEIGHT or DDSD_WIDTH or DDSD_PIXELFORMAT;
  DDSD.ddpfPixelFormat.dwSize := SizeOf(TDDPixelFormat);
  DDSD.ddpfPixelFormat.dwFlags := DDPF_RGB;
  DDSD.ddpfPixelFormat.dwRGBBitCount := PFIDtoMASK(APixelFormatID,
    Integer(DDSD.ddpfPixelFormat.dwRBitMask), Integer(DDSD.ddpfPixelFormat.dwGBitMask),
    Integer(DDSD.ddpfPixelFormat.dwBBitMask), Integer(DDSD.ddpfPixelFormat.dwRGBAlphaBitMask));
  if cfVideoMemory in AFlags then
  begin
    DDSD.ddsCaps.dwCaps := DDSCAPS_VIDEOMEMORY or DDSCAPS_OFFSCREENPLAIN;
    Result := DD.CreateSurface(DDSD, S, nil);
    if Succeeded(Result) then FStatus := FStatus + [ssVideoMemory];
  end;
  if (S = nil) and (cfSystemMemory in AFlags) then
  begin
    DDSD.ddsCaps.dwCaps := DDSCAPS_SYSTEMMEMORY or DDSCAPS_OFFSCREENPLAIN;
    Result := DD.CreateSurface(DDSD, S, nil);
  end;
  if Succeeded(Result) then
    Result := S.QueryInterface(IID_IDirectDrawSurface2, FSurface);
  S := nil;
  if Succeeded(Result) then FStatus := FStatus + [ssCreated];
end;

destructor TDDrawSurface.Destroy;
begin
  if FSurface <> nil then
  begin
    while FSurface.GetFlipStatus(DDGFS_ISFLIPDONE) = DDERR_WASSTILLDRAWING do;
    while FSurface.GetBltStatus(DDGBS_CANBLT) = DDERR_WASSTILLDRAWING do;
    FSurface := nil;
  end;
  inherited Destroy;
end;

function TDDrawSurface.Lost: Boolean;
begin
  Result := (FSurface <> nil) and (FSurface.IsLost = DDERR_SURFACELOST);
end;

function TDDrawSurface.Blt(Dest: TSurface; SrcRect: PRect; X, Y: Integer): HResult;
var
  R: TRect;
begin
  if ssLocked in FStatus then raise Exception.Create('SURFACE IS LOCKED');
  if Dest is TDDrawSurface then
  begin
    if ssLocked in TDDrawSurface(Dest).FStatus then raise Exception.Create('DESTSURFACE IS LOCKED');
    if SrcRect = nil then
    begin
      R.Left := 0;
      R.Right := FWidth;
      R.Top := 0;
      R.Bottom := FHeight;
      SrcRect := @R;
    end;
    if (ssVideoMemory in FStatus) and (ssVideoMemory in TDDrawSurface(Dest).FStatus) then
      Result := TDDrawSurface(Dest).FSurface.BltFast(X, Y, FSurface, SrcRect, DDBLTFAST_WAIT)
    else
      Result := inherited Blt(Dest, SrcRect, X, Y);
  end
  else
    Result := inherited Blt(Dest, SrcRect, X, Y);
  if Result = DDERR_SURFACELOST then
  begin
    if FSurface.IsLost = DDERR_SURFACELOST then
    begin
      if Assigned(FOnSurfaceLost) then
      begin
        FOnSurfaceLost(Self);
        if FSurface.IsLost <> DDERR_SURFACELOST then Result := Blt(Dest, SrcRect, X, Y);
      end;
    end
    else if Dest is TDDrawSurface then
      if (TDDrawSurface(Dest).FSurface.IsLost = DDERR_SURFACELOST) and Assigned(TDDrawSurface(Dest).FOnSurfaceLost) then
      begin
        TDDrawSurface(Dest).FOnSurfaceLost(Self);
        if TDDrawSurface(Dest).FSurface.IsLost <> DDERR_SURFACELOST then Result := Blt(Dest, SrcRect, X, Y);
      end;
  end;
end;

function TDDrawSurface.BltColorKey(Dest: TSurface; SrcRect: PRect; X, Y: Integer; ColorKey: TColor): HResult;
var
  Key: TDDColorKey;
  R: TRect;
  DR: TRect;
begin
  if Dest is TDDrawSurface then
  begin
    if SrcRect = nil then
    begin
      R.Left := 0;
      R.Right := FWidth;
      R.Top := 0;
      R.Bottom := FHeight;
      SrcRect := @R;
    end;
    Key.dwColorSpaceLowValue := ColorKey;
    Key.dwColorSpaceHighValue := ColorKey;
    Result := FSurface.SetColorKey(DDCKEY_SRCBLT, @Key);
    if Succeeded(Result) then
      if (ssVideoMemory in FStatus) and (ssVideoMemory in TDDrawSurface(Dest).FStatus) then
        Result := TDDrawSurface(Dest).FSurface.BltFast(X, Y, FSurface, SrcRect, DDBLTFAST_SRCCOLORKEY or DDBLTFAST_WAIT)
      else
      begin
        DR.Left := X;
        DR.Top := Y;
        DR.Right := SrcRect.Right - SrcRect.Left + X;
        DR.Bottom := SrcRect.Bottom - SrcRect.Top + Y;
        Result := TDDrawSurface(Dest).FSurface.Blt(@DR, FSurface, SrcRect, DDBLT_WAIT or DDBLT_KEYSRC, nil);
      end;
    if Failed(Result) then Result := inherited BltColorKey(Dest, SrcRect, X, Y, ColorKey);
  end
  else
    Result := inherited BltColorKey(Dest, SrcRect, X, Y, ColorKey);
  if Result = DDERR_SURFACELOST then
  begin
    if FSurface.IsLost = DDERR_SURFACELOST then
    begin
      if Assigned(FOnSurfaceLost) then
      begin
        FOnSurfaceLost(Self);
        if FSurface.IsLost <> DDERR_SURFACELOST then Result := BltColorKey(Dest, SrcRect, X, Y, ColorKey);
      end;
    end
    else if Dest is TDDrawSurface then
      if (TDDrawSurface(Dest).FSurface.IsLost = DDERR_SURFACELOST) and Assigned(TDDrawSurface(Dest).FOnSurfaceLost) then
      begin
        TDDrawSurface(Dest).FOnSurfaceLost(Self);
        if TDDrawSurface(Dest).FSurface.IsLost <> DDERR_SURFACELOST then Result := BltColorKey(Dest, SrcRect, X, Y, ColorKey);
      end;
  end;
end;

function DDSDtoSurfaceDesc(const DDSD: TDDSurfaceDesc; var SD: TSurfaceDesc): HResult;
begin
  Result := DD_OK;
  FillChar(SD, SizeOf(SD), 0);
  SD.Width := DDSD.dwWidth;
  SD.Height := DDSD.dwHeight;
  SD.Pitch := DDSD.lPitch;
  SD.BitCount := DDSD.ddpfPixelFormat.dwRGBBitCount;
  SD.ClipRect.Left := 0;
  SD.ClipRect.Right := DDSD.dwWidth;
  SD.ClipRect.Top := 0;
  SD.ClipRect.Bottom := DDSD.dwHeight;
  SD.Data := DDSD.lpSurface;
  SD.PixelFormatID := MASKtoPFID(DDSD.ddpfPixelFormat.dwRGBBitCount, DDSD.ddpfPixelFormat.dwRBitMask,
    DDSD.ddpfPixelFormat.dwGBitMask, DDSD.ddpfPixelFormat.dwBBitMask, DDSD.ddpfPixelFormat.dwRGBAlphaBitMask);
  SD.RMask := DDSD.ddpfPixelFormat.dwRBitMask;
  SD.GMask := DDSD.ddpfPixelFormat.dwGBitMask;
  SD.BMask := DDSD.ddpfPixelFormat.dwBBitMask;
  SD.AMask := DDSD.ddpfPixelFormat.dwRGBAlphaBitMask;
end;

function TDDrawSurface.GetPixelFormatID: Integer;
begin
  Result := FPixelFormatID;
end;

function TDDrawSurface.GetWidth: Integer;
begin
  Result := FWidth;
end;

function TDDrawSurface.GetHeight: Integer;
begin
  Result := FHeight;
end;

function TDDrawSurface.Lock(var SD: TSurfaceDesc): HResult;
var
  DDSD: TDDSurfaceDesc;
begin
  if FLockCount = 0 then
  begin
    FillChar(DDSD, SizeOf(DDSD), 0);
    DDSD.dwSize := SizeOf(DDSD);
    repeat
      Result := FSurface.Lock(nil, DDSD, DDLOCK_WAIT, 0);
    until Result <> DDERR_WASSTILLDRAWING;
    if Succeeded(Result) then
    begin
      Inc(FLockCount);
      FStatus := FStatus + [ssLocked];
      FillChar(SD, SizeOf(SD), 0);
      SD.Width := DDSD.dwWidth;
      SD.Height := DDSD.dwHeight;
      SD.Pitch := DDSD.lPitch;
      SD.ClipRect.Left := 0;
      SD.ClipRect.Right := DDSD.dwWidth;
      SD.ClipRect.Top := 0;
      SD.ClipRect.Bottom := DDSD.dwHeight;
      SD.Data := DDSD.lpSurface;
      SD.PixelFormatID := FPixelFormatID;
      SD.BitCount := DDSD.ddpfPixelFormat.dwRGBBitCount;
      SD.RMask := DDSD.ddpfPixelFormat.dwRBitMask;
      SD.GMask := DDSD.ddpfPixelFormat.dwGBitMask;
      SD.BMask := DDSD.ddpfPixelFormat.dwBBitMask;
      SD.AMask := DDSD.ddpfPixelFormat.dwRGBAlphaBitMask;
    end
    else if (Result = DDERR_SURFACELOST) and Assigned(FOnSurfaceLost) then
    begin
      FOnSurfaceLost(Self);
      if FSurface.IsLost <> DDERR_SURFACELOST then Result := Lock(SD);
    end;
    if Succeeded(Result) then Move(SD, FSurfaceDesc, SizeOf(SD));
  end
  else
  begin
    Inc(FLockCount);
    Move(FSurfaceDesc, SD, SizeOf(SD));
    Result := DD_OK;
  end;
end;

function TDDrawSurface.Unlock: HResult;
begin
  Assert(FLockCount <> 0, 'Invalid Unlock');
  if FLockCount = 1 then
  begin
    Result := FSurface.Unlock(nil);
    if Succeeded(Result) then
    begin
      Dec(FLockCount);
      if FLockExCount = 0 then FStatus := FStatus - [ssLocked];
    end;
  end
  else
  begin
    Dec(FLockCount);
    Result := DD_OK;
  end;
end;

function TDDrawSurface.LockEx(var SD: TSurfaceDesc; const R: TRect): HResult;
var
  DDSD: TDDSurfaceDesc;
begin
  FillChar(DDSD, SizeOf(DDSD), 0);
  DDSD.dwSize := SizeOf(DDSD);
  repeat
    Result := FSurface.Lock(@R, DDSD, DDLOCK_WAIT, 0);
  until Result <> DDERR_WASSTILLDRAWING;
  if Succeeded(Result) then
  begin
    Inc(FLockExCount);
    FStatus := [ssLocked] + FStatus;
    FillChar(SD, SizeOf(SD), 0);
    SD.Width := R.Right - R.Left;
    SD.Height := R.Bottom - R.Top;
    SD.Pitch := DDSD.lPitch;
    SD.ClipRect.Left := 0;
    SD.ClipRect.Right := SD.Width;
    SD.ClipRect.Top := 0;
    SD.ClipRect.Bottom := SD.Height;
    SD.Data := DDSD.lpSurface;
    SD.PixelFormatID := FPixelFormatID;
    SD.BitCount := DDSD.ddpfPixelFormat.dwRGBBitCount;
    SD.RMask := DDSD.ddpfPixelFormat.dwRBitMask;
    SD.GMask := DDSD.ddpfPixelFormat.dwGBitMask;
    SD.BMask := DDSD.ddpfPixelFormat.dwBBitMask;
    SD.AMask := DDSD.ddpfPixelFormat.dwRGBAlphaBitMask;
  end
  else if (Result = DDERR_SURFACELOST) and Assigned(FOnSurfaceLost) then
  begin
    FOnSurfaceLost(Self);
    if FSurface.IsLost <> DDERR_SURFACELOST then Result := LockEx(SD, R);
  end;
end;

function TDDrawSurface.UnlockEx(const SD: TSurfaceDesc): HResult;
begin
  Result := FSurface.Unlock(SD.Data);
  if Succeeded(Result) then
  begin
    Dec(FLockExCount);
    if (FLockExCount = 0) and (FLockExCount = 0) then FStatus := FStatus - [ssLocked];   // sic
  end;
end;

function TDDrawSurface.Resize(AWidth, AHeight: Integer): HResult;
begin
  if (AWidth <> FWidth) or (AHeight <> FHeight) or
    ((FSurface <> nil) and (FSurface.IsLost = DDERR_SURFACELOST)) then
    Result := CreateSurface(AWidth, AHeight, FPixelFormatID, FCreationFlags)
  else
    Result := DD_OK;
end;

function TDDrawSurface.Restore: HResult;
begin
  if (FSurface <> nil) and (FSurface.IsLost = DDERR_SURFACELOST) then
    Result := FSurface.Restore
  else
    Result := DD_OK;
end;

function TDDrawSurface.AsyncCls(Color: TColor): HResult;
var
  R: TRect;
  Fx: TDDBltFX;
  Count, Value, I: Integer;
begin
  R.Top := 0;
  R.Bottom := FHeight;
  R.Left := 0;
  R.Right := FWidth;
  Fx.dwSize := SizeOf(Fx);
  Fx.dwFillColor := Color2PixelInfo(Color, FPixelFormatID, nil);
  while FSurface.GetBltStatus(DDGBS_CANBLT) = DDERR_WASSTILLDRAWING do;
  Result := FSurface.Blt(@R, nil, nil, DDBLT_COLORFILL or DDBLT_ASYNC, @Fx);
  if Result = DDERR_UNSUPPORTED then
  begin
    if FLockCount <> 0 then
      with FSurfaceDesc do
      begin
        Count := (Width * BitCount) shr 3;
        case BitCount of
          8: Value := Fx.dwFillColor shl 24 + Fx.dwFillColor shl 16 + Fx.dwFillColor shl 8 + Fx.dwFillColor;
          16: Value := Fx.dwFillColor shl 16 + Fx.dwFillColor;
          32: Value := Fx.dwFillColor;
        else
          Value := 0;
        end;
        for I := 0 to Height - 1 do
          FillInt(Pointer(Integer(Data) + Pitch * I)^, Count, Value);
      end;
    Result := DD_OK;
  end;
  if (Result = DDERR_SURFACELOST) and Assigned(FOnSurfaceLost) then
  begin
    FOnSurfaceLost(Self);
    if FSurface.IsLost <> DDERR_SURFACELOST then Result := Cls(Color);
  end;
end;

function TDDrawSurface.Cls(Color: TColor): HResult;
var
  Pixel: Integer;
  SD: TSurfaceDesc;
  I: Integer;
begin { Match trials (4): named temporaries, with scopes, Pointer casts, zero-shift scheduling, identity assignments; still differs. }
  Pixel := Color2PixelInfo(Color, TDDrawSurface(Self).FPixelFormatID, nil);
  if FLockCount <> 0 then
  begin
    with FSurfaceDesc do
    begin
      Result := DD_OK;
      case BitCount of
        8: for I := 0 to Height - 1 do
             FillChar(Pointer(Integer(Data) + Pitch * I)^, Width, Pixel);
        16: for I := 0 to Height - 1 do
              FillWord(Pointer(Integer(Data) + Pitch * I)^, Width, Pixel);
        24: for I := 0 to Height - 1 do
              FillTrippleByte(Pointer(Integer(Data) + Pitch * I)^, Width, Pixel);
        32: for I := 0 to Height - 1 do
              FillInt(Pointer(Integer(Data) + Pitch * I)^, Width, Pixel);
      else
        Result := GFXE_NOTSUPPORTED;
      end;
    end;
  end
  else
  begin
    Result := Lock(SD);
    if Succeeded(Result) then
    begin
      case SD.BitCount of
        8: for I := 0 to SD.Height - 1 do
             FillChar(Pointer(Integer(SD.Data) + SD.Pitch * I)^, SD.Width, Pixel);
        16: for I := 0 to SD.Height - 1 do
              FillWord(Pointer(Integer(SD.Data) + SD.Pitch * I)^, SD.Width, Pixel);
        24: for I := 0 to SD.Height - 1 do
              FillTrippleByte(Pointer(Integer(SD.Data) + SD.Pitch * I)^, SD.Width, Pixel);
        32: for I := 0 to SD.Height - 1 do
              FillInt(Pointer(Integer(SD.Data) + SD.Pitch * I)^, SD.Width, Pixel);
      else
        Result := GFXE_NOTSUPPORTED;
      end;
      Unlock;
    end;
  end;
  if (Result = DDERR_SURFACELOST) and Assigned(FOnSurfaceLost) then
  begin
    FOnSurfaceLost(Self);
    if FSurface.IsLost <> DDERR_SURFACELOST then Result := Cls(Color);
  end;
end;
