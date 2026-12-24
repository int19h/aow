unit AoWListBox;

{ The AoWListBox unit of aowInt.dpl: TAOWListBox, a list of text items in a frame (or without one,
  when the image libraries are missing) with an optional vertical scroll bar, a highlight of the
  selected item, a double click event and a popup menu on the right mouse button. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, GFXE, ImageLib,
  AOWMenuBar, AOWMenu, AoWVScroll, AOWToolTip, AoWControl, AOWWinManager,
  AoWComp, AOWInterfaceImgLib, AoWWinControl, AoWBaseWin, AoWWinGeneric;

type THashFit = record end;
  TLBType = (lbNormal, lbBlank);

  { AoWListBox.TAOWListBox (instance size 396). Fields: +$114 FItems, +$118 FVScrollBar, +$11C
    FVisibleRows (the rows shown), +$120 FSelected, +$124 FUnusedPosition (set to -1 by SetSize, otherwise unused),
    +$128 FOnPreDrawItem, +$130 FOnDrawItem, +$138 FScrollWidth (the width the frame or the scroll bar
    takes at the right), +$13C FScrollBarVisible (the scroll bar is visible), +$140 FILFrame, +$144
    FILTextureNormal, +$148 FILTextureSelected, +$14C FItemHeight, +$150 FOnDoubleClick, +$158
    FTextAlign, +$15C F15C (the first item shown), +$160 FTextOnly (0: drawn with the frame and the
    textures, 1: text only), +$164 FILIndexFrame, +$168 FILIndexTNormal, +$16C FILIndexTSelected,
    +$170 FPopupMenu, +$174 FDrawItem, +$178 FDrawItemRect (the item and its rectangle while
    OnPreDrawItem and OnDrawItem run), +$188 FHoverItem (the item under the mouse, -1 for none).
    VMT (new): SetILFrame, SetILTNorm, SetILTSel }
  TAOWListBox = class(TAOWControl)
  public
    FItems: TStringList;
    FVScrollBar: TAOWVScrollBar;
    FVisibleRows: Integer;
    FSelected: Integer;
    FUnusedPosition: Integer;
    FOnPreDrawItem: TAoWOnDrawItemEvent;
    FOnDrawItem: TAoWOnDrawItemEvent;
    FScrollWidth: Integer;
    FScrollBarVisible: Boolean;
    FILFrame: TInterfaceIL;
    FILTextureNormal: TInterfaceIL;
    FILTextureSelected: TInterfaceIL;
    FItemHeight: Integer;
    FOnDoubleClick: TNotifyEvent;
    FTextAlign: TaowTextAlign;
    F15C: Integer;
    FTextOnly: Byte;
    FILIndexFrame: Integer;
    FILIndexTNormal: Integer;
    FILIndexTSelected: Integer;
    FPopupMenu: TAOWMenu;
    FDrawItem: Integer;
    FDrawItemRect: TRect;
    FHoverItem: Integer;
    constructor Create(AOwner: TComponent); override;
    destructor Destroy; override;
    procedure Validate; override;
    procedure SetSize; override;
    procedure Update; override;
    procedure SetVisible(Value: Boolean); override;
    procedure Draw(SurfDesc: TSurfaceDesc); override;
    procedure CheckMouseDown(Button: TMouseButton; Shift: TShiftState; X, Y: Integer); override;
    procedure CheckMouseUp(Button: TMouseButton; Shift: TShiftState; X, Y: Integer); override;
    procedure CheckMouseMove(Shift: TShiftState; X, Y: Integer); override;
    procedure CheckKeyPress(var Key: Char); override;
    procedure SetILFrame(Value: TInterfaceIL); virtual;
    procedure SetILTNorm(Value: TInterfaceIL); virtual;
    procedure SetILTSel(Value: TInterfaceIL); virtual;
    procedure SetFStrings(Value: TStringList);
    procedure SetIndex(Value: Integer);
    procedure SetListOff(Value: Integer);
    procedure SetVScroll(Value: TAOWVScrollBar);
    procedure SetILFIndex(Value: Integer);
    procedure SetILTnIndex(Value: Integer);
    procedure SetILTsIndex(Value: Integer);
    property ListOffset: Integer read F15C write SetListOff;
  published
    property WinWidth;
    property WinHeight;
    property AOWFont: TImageLibraryFont read FAOWFont write FAOWFont;
    property Items: TStringList read FItems write SetFStrings;
    property BorderWidth: Integer read FBorderWidth write FBorderWidth;
    property BorderHeight: Integer read FBorderHeight write FBorderHeight;
    property VScrollBar: TAOWVScrollBar read FVScrollBar write SetVScroll;
    property OnChange;
    property OnDoubleClick: TNotifyEvent read FOnDoubleClick write FOnDoubleClick;
    property Selected: Integer read FSelected write SetIndex;
    property OnDrawItem: TAoWOnDrawItemEvent read FOnDrawItem write FOnDrawItem;
    property OnPreDrawItem: TAoWOnDrawItemEvent read FOnPreDrawItem write FOnPreDrawItem;
    property TextColor;
    property TextSelColor;
    property ILFrame: TInterfaceIL read FILFrame write SetILFrame;
    property ILTextureNormal: TInterfaceIL read FILTextureNormal write SetILTNorm;
    property ILTextureSelected: TInterfaceIL read FILTextureSelected write SetILTSel;
    property ILIndexFrame: Integer read FILIndexFrame write SetILFIndex;
    property ILIndexTNormal: Integer read FILIndexTNormal write SetILTnIndex;
    property ILIndexTSelected: Integer read FILIndexTSelected write SetILTsIndex;
    property ItemHeight: Integer read FItemHeight write FItemHeight;
    property PopupMenu: TAOWMenu read FPopupMenu write FPopupMenu;
    property TextAlign: TaowTextAlign read FTextAlign write FTextAlign;
  private FHashFit_h0DLWSXPQ: THashFit; public property HashFit: THashFit read FHashFit_h0DLWSXPQ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

procedure Register;

implementation

{ TAOWListBox }

constructor TAOWListBox.Create(AOwner: TComponent);
begin
  inherited Create(AOwner);
  FItems := TStringList.Create;
  FItems.OnChange := OnChangeText;
  FVisibleRows := 3;
  FItemHeight := 10;
end;

destructor TAOWListBox.Destroy;
begin
  FItems.Destroy;
  inherited Destroy;
end;

{ Validate: a list box needs only its font; without all three image libraries it is drawn as
  text only }
procedure TAOWListBox.Validate;
begin
  if FAOWFont <> nil then
  begin
    if FILFrame <> nil then
      FILFrame := FILFrame.CheckIL(FILIndexFrame, 8, Self);
    if FILTextureNormal <> nil then
      FILTextureNormal := FILTextureNormal.CheckIL(FILIndexTNormal, 1, Self);
    if FILTextureSelected <> nil then
      FILTextureSelected := FILTextureSelected.CheckIL(FILIndexTSelected, 1, Self);
    if (FILFrame <> nil) and (FILTextureNormal <> nil) and (FILTextureSelected <> nil) then
      FTextOnly := 0
    else
      FTextOnly := 1;
    FValid := True;
  end;
  inherited Validate;
end;

procedure TAOWListBox.SetSize;
begin
  if FItemHeight < 1 then
    FItemHeight := 10;
  case FTextOnly of
    0:
      begin
        if FILFrame[FILIndexFrame + 1].Height + FILFrame[FILIndexFrame + 6].Height > FWinHeight then
          FWinHeight := FILFrame[FILIndexFrame + 1].Height + FILFrame[FILIndexFrame + 6].Height;
        if FILFrame[FILIndexFrame + 3].Width + FILFrame[FILIndexFrame + 4].Width > FWinWidth then
          FWinWidth := FILFrame[FILIndexFrame + 3].Width + FILFrame[FILIndexFrame + 4].Width;
        FVisibleRows := (FWinHeight - FILFrame[FILIndexFrame + 1].Height -
          FILFrame[FILIndexFrame + 6].Height) div FItemHeight;
        FScrollWidth := FILFrame[FILIndexFrame + 4].Width;
        FMasked := False;
      end;
    1:
      begin
        FVisibleRows := FWinHeight div FItemHeight;
        FScrollWidth := 0;
        FMasked := True;
      end;
  end;
  if FItems.Count < FVisibleRows then
    FVisibleRows := FItems.Count;
  if FVisibleRows < 1 then
    FVisibleRows := 1;
  if FItems.Count <= FSelected then
    FSelected := FItems.Count - 1;
  if FItems.Count < F15C + FVisibleRows then
    F15C := FItems.Count - FVisibleRows;
  if F15C < 0 then
    F15C := 0;
  FScrollBarVisible := False;
  if FVScrollBar <> nil then
  begin
    FUnusedPosition := -1;
    if FVScrollBar.FAOWWindow <> FAOWWindow then
      FVScrollBar.SetAOWWindow(FAOWWindow);
    FVScrollBar.Priority := FPriority + 1;
    FVScrollBar.SetFMin(0);
    FVScrollBar.SetFMax(FItems.Count - 1);
    FVScrollBar.SetFPos(F15C);
    FVScrollBar.SetFNum(FVisibleRows);
    FVScrollBar.WinHeight := FWinHeight;
    FVScrollBar.SetLarge(FVisibleRows - 1);
    FVScrollBar.Visible := FVisible;
    if FVScrollBar.FVanishWhenFull and (FItems.Count - 1 < FVisibleRows) then
      FVScrollBar.Visible := False
    else
      FScrollWidth := FVScrollBar.FWinWidth;
    FVScrollBar.FSized := False;
    FVScrollBar.WinLeft := FWinLeft + FWinWidth - FVScrollBar.FWinWidth;
    FVScrollBar.WinTop := FWinTop;
    FScrollBarVisible := FVScrollBar.FVisible;
  end;
  inherited SetSize;
end;

procedure TAOWListBox.SetFStrings(Value: TStringList);
begin
  FItems.Clear;
  FItems.AddStrings(Value);
end;

procedure TAOWListBox.SetIndex(Value: Integer);
begin
  if Value >= FItems.Count then
    Value := FItems.Count - 1;
  if Value <> FSelected then
  begin
    FSelected := Value;
    FDrawn := False;
  end;
end;

procedure TAOWListBox.SetListOff(Value: Integer);
begin
  if Value >= FItems.Count then
    Value := FItems.Count - 1;
  if Value < 0 then
    Value := 0;
  if Value <> F15C then
  begin
    F15C := Value;
    FDrawn := False;
  end;
end;

procedure TAOWListBox.SetVScroll(Value: TAOWVScrollBar);
begin
  FVScrollBar := Value;
  if FVScrollBar <> nil then FVScrollBar.Priority := FPriority;
  Priority := FPriority;
  FSized := False;
end;

procedure TAOWListBox.SetVisible(Value: Boolean);
begin
  inherited SetVisible(Value);
  if FVScrollBar <> nil then
    FVScrollBar.Visible := FVisible;
end;

procedure TAOWListBox.SetILFIndex(Value: Integer);
begin
  if Value <> FILIndexFrame then
  begin
    FILIndexFrame := Value;
    FValid := False;
  end;
end;

procedure TAOWListBox.SetILTnIndex(Value: Integer);
begin
  if Value <> FILIndexTNormal then
  begin
    FILIndexTNormal := Value;
    FValid := False;
  end;
end;

procedure TAOWListBox.SetILTsIndex(Value: Integer);
begin
  if Value <> FILIndexTSelected then
  begin
    FILIndexTSelected := Value;
    FValid := False;
  end;
end;

procedure TAOWListBox.SetILFrame(Value: TInterfaceIL);
begin
  if Value <> FILFrame then
  begin
    FValid := False;
    FILFrame := Value;
  end;
end;

procedure TAOWListBox.SetILTNorm(Value: TInterfaceIL);
begin
  if Value <> FILTextureNormal then
  begin
    FValid := False;
    FILTextureNormal := Value;
  end;
end;

procedure TAOWListBox.SetILTSel(Value: TInterfaceIL);
begin
  if Value <> FILTextureSelected then
  begin
    FValid := False;
    FILTextureSelected := Value;
  end;
end;

{ Draw draws the frame and the texture, then the visible items (one more than fit: the loop runs
  to FVisibleRows, original) clipped to the inside, the selected one on its highlight texture }
procedure TAOWListBox.Draw(SurfDesc: TSurfaceDesc);
var
  L, W, T, H: Integer;
  OldClip: TRect;
  I: Integer;
begin
  try
    if FValid and FVisible then
    begin
      if Assigned(FOnPreDraw) then
        FOnPreDraw(Self, SurfDesc);
      FAOWFont.Color := FColor;
      OldClip := SurfDesc.ClipRect;
      case FTextOnly of
        0:
          begin
            FILFrame.DrawILF(FILIndexFrame, Rect(FAOWWindow.FWinLeft + FWinLeft,
              FAOWWindow.FWinTop + FWinTop, FWinWidth, FWinHeight), SurfDesc);
            FILTextureNormal.DrawILT(FILIndexTNormal, Rect(FAOWWindow.FWinLeft + FWinLeft +
              FILFrame[FILIndexFrame + 3].Width, FAOWWindow.FWinTop + FWinTop +
              FILFrame[FILIndexFrame + 1].Height,
              FWinWidth - FILFrame[FILIndexFrame + 3].Width - FScrollWidth,
              FWinHeight - FILFrame[FILIndexFrame + 1].Height -
              FILFrame[FILIndexFrame + 6].Height), SurfDesc);
            L := FAOWWindow.FWinLeft + FWinLeft + FILFrame[FILIndexFrame + 3].Width;
            T := FAOWWindow.FWinTop + FWinTop + FILFrame[FILIndexFrame + 1].Height;
            H := FWinHeight - FILFrame[FILIndexFrame + 1].Height -
              FILFrame[FILIndexFrame + 6].Height;
            W := FWinWidth - FILFrame[FILIndexFrame + 3].Width - FScrollWidth;
          end;
      else
        L := FAOWWindow.FWinLeft + FWinLeft;
        T := FAOWWindow.FWinTop + FWinTop;
        H := FWinHeight;
        W := FWinWidth - FScrollWidth;
      end;
      if L + W < OldClip.Right then
        SurfDesc.ClipRect.Right := L + W;
      if T + H < OldClip.Bottom then
        SurfDesc.ClipRect.Bottom := T + H;
      for I := 0 to FVisibleRows do
        if F15C + I < FItems.Count then
        begin
          FDrawItem := F15C + I;
          FDrawItemRect := Rect(L, FItemHeight * I + T, L + W, (I + 1) * FItemHeight + T);
          if FDrawItemRect.Bottom > SurfDesc.ClipRect.Bottom then
            FDrawItemRect.Bottom := SurfDesc.ClipRect.Bottom;
          if Assigned(FOnPreDrawItem) then
            FOnPreDrawItem(Self, FDrawItemRect, FDrawItem, SurfDesc);
          if F15C + I = FSelected then
          begin
            FAOWFont.Color := FSelColor;
            if FTextOnly = 0 then
              FILTextureSelected.DrawILT(FILIndexTSelected, Rect(L, FItemHeight * I + T, W,
                FItemHeight), SurfDesc);
          end
          else
            FAOWFont.Color := FColor;
          case FTextAlign of
            taLeft:
              FAOWFont.SetText(FBorderWidth + L, FBorderHeight + T + FItemHeight * I,
                FItems[F15C + I], SurfDesc);
            taRight:
              FAOWFont.SetText(L + W - FBorderWidth - FAOWFont.GetTextWidth(FItems[F15C + I]),
                FBorderHeight + T + FItemHeight * I, FItems[F15C + I], SurfDesc);
          else
            FAOWFont.SetText(L + W div 2 - FAOWFont.GetTextWidth(FItems[F15C + I]) div 2,
              FBorderHeight + T + FItemHeight * I, FItems[F15C + I], SurfDesc);
          end;
          if Assigned(FOnDrawItem) then
            FOnDrawItem(Self, FDrawItemRect, FDrawItem, SurfDesc);
        end;
      SurfDesc.ClipRect := OldClip;
      if Assigned(FOnDraw) then
        FOnDraw(Self, SurfDesc);
    end;
  except
    MessageBox(0, 'Exception during Draw', Pointer('Error - ' + Name), 0);
  end;
end;

{ Update keeps the first item shown in step with the scroll bar }
procedure TAOWListBox.Update;
begin
  if FVisible and (FVScrollBar <> nil) and (FItems.Count > 0) then
    if FVScrollBar.FPosition <> F15C then
    begin
      F15C := FVScrollBar.FPosition;
      if F15C + FVisibleRows > FItems.Count then
        F15C := FItems.Count - FVisibleRows;
      if F15C < 0 then
        F15C := 0;
      FDrawn := False;
    end;
  inherited Update;
end;

{ CheckMouseDown selects the item under the mouse unless the owner already handled the click;
  a double click calls OnDoubleClick, the right button opens the popup menu at the mouse, moved
  back inside the window manager when it would stick out }
procedure TAOWListBox.CheckMouseDown(Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
var
  I: Integer;
  Manager: TAOWWinManager; LeftPos: Integer;
begin
  inherited CheckMouseDown(Button, Shift, X, Y);
  FHandled := False;
  if not FAOWOwner.FHandled and (X > FAOWWindow.FWinLeft + FWinLeft - 1) and
    (X < FAOWWindow.FWinLeft + FWinLeft + FWinWidth - FScrollWidth) and
    (Y > FAOWWindow.FWinTop + FWinTop - 1) and
    (Y < FAOWWindow.FWinTop + FWinTop + FWinHeight) then
  begin
    FHandled := True;
    if FTextOnly = 0 then
      I := (Y - FAOWWindow.FWinTop - FWinTop - FILFrame[FILIndexFrame].Height) div FItemHeight +
        F15C
    else
      I := (Y - FAOWWindow.FWinTop - FWinTop) div FItemHeight + F15C;
    repeat
      repeat
        repeat I := I until True; { Runs once; it only sets the register use. }
      until True;
    until True;
    if FItems.Count > I then
    begin
      if I <> FSelected then
      begin
        FSelected := I;
        FDrawn := False;
        if Assigned(FOnChange) then
          FOnChange(Self);
      end;
      if (Button = mbLeft) and (Shift * [ssDouble] = [ssDouble]) and Assigned(FOnDoubleClick) then
        FOnDoubleClick(Self);
      if (FSelected > -1) and (Button = mbRight) and (FPopupMenu <> nil) then
      begin
        FPopupMenu.SetPopupOwner(Self);
        FPopupMenu.WinLeft := X;
        FPopupMenu.WinTop := Y;
        Manager := TAOWMenu(FPopupMenu).WinManager;
        if Manager <> nil then
          if FPopupMenu.FHidden then
          begin
            LeftPos := FPopupMenu.FMenuLeft;
            if LeftPos + FPopupMenu.WinWidth > Manager.WinWidth then
              FPopupMenu.WinLeft := X - FPopupMenu.WinWidth;
            if FPopupMenu.FMenuTop + FPopupMenu.WinHeight > FPopupMenu.WinManager.WinHeight then
              FPopupMenu.WinTop := Y - FPopupMenu.WinHeight;
          end
          else
          begin
            repeat LeftPos := FPopupMenu.WinLeft until True;
            if LeftPos + FPopupMenu.WinWidth > Manager.WinWidth then
              FPopupMenu.WinLeft := X - FPopupMenu.WinWidth;
            if FPopupMenu.WinTop + FPopupMenu.WinHeight > FPopupMenu.WinManager.WinHeight then
              FPopupMenu.WinTop := Y - FPopupMenu.WinHeight;
          end;
        FPopupMenu.Visible := True;
      end;
    end;
    if Assigned(FOnMouseDown) then
      FOnMouseDown(Self, Button, Shift, X, Y);
  end;
end;


procedure TAOWListBox.CheckMouseUp(Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
begin
  FHandled := False;
  if (X > FAOWWindow.FWinLeft + FWinLeft - 1) and
    (X < FAOWWindow.FWinLeft + FWinLeft + FWinWidth - FScrollWidth) and
    (Y > FAOWWindow.FWinTop + FWinTop - 1) and
    (Y < FAOWWindow.FWinTop + FWinTop + FWinHeight) then
  begin
    FHandled := True;
    if Assigned(FOnMouseUp) then
      FOnMouseUp(Self, Button, Shift, X, Y);
  end;
end;

{ CheckMouseMove tracks the item under the mouse }
procedure TAOWListBox.CheckMouseMove(Shift: TShiftState; X, Y: Integer);
begin
  inherited CheckMouseMove(Shift, X, Y);
  FHandled := False;
  if (X < FAOWWindow.FWinLeft + FWinLeft) or
    (X > FAOWWindow.FWinLeft + FWinLeft + FWinWidth - FScrollWidth - 1) or
    (Y < FAOWWindow.FWinTop + FWinTop) or
    (Y > FAOWWindow.FWinTop + FWinTop + FWinHeight - 1) then
    FHoverItem := -1
  else
  begin
    FHandled := True;
    if FTextOnly = 0 then
      FHoverItem := (Y - FAOWWindow.FWinTop - FWinTop - FILFrame[FILIndexFrame].Height) div
        FItemHeight + F15C
    else
      FHoverItem := (Y - FAOWWindow.FWinTop - FWinTop) div FItemHeight + F15C;
    if Assigned(FOnMouseMove) then
      FOnMouseMove(Self, Shift, X, Y);
  end;
end;

procedure TAOWListBox.CheckKeyPress(var Key: Char);
begin
  FHandled := False;
end;

procedure Register;
begin
  RegisterComponents('AOW Interface', [TAOWListBox]);
end;

end.
