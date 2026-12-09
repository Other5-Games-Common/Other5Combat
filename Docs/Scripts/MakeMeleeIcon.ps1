# Draws Other5Combat's melee icon (white on transparent, 256 px, like T_Icon_Dash): a pistol swung butt-first with
# a motion arc and an impact burst. Output: Docs/Art/T_Icon_Melee.png; import it as /Other5Combat/UI/Hud/T_Icon_Melee
# (SetupGunMelee.py does). Rerunnable.
param([string]$Out = (Join-Path $PSScriptRoot '..\Art\T_Icon_Melee.png'))
Add-Type -AssemblyName System.Drawing
New-Item -ItemType Directory -Force (Split-Path $Out) | Out-Null
$S = 256
$bmp = New-Object System.Drawing.Bitmap $S, $S, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.Clear([System.Drawing.Color]::Transparent)
$white = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::White)

# Motion arc: three swept strokes behind the gun, fading.
foreach ($i in 0..2) {
	$alpha = 200 - $i * 60
	$pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb($alpha, 255, 255, 255)), (14 - $i * 4)
	$pen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round; $pen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
	$r = 128 - $i * 20
	$g.DrawArc($pen, 96 - $r, 96 - $r, $r * 2, $r * 2, -50 + $i * 8, 75 - $i * 12)
	$pen.Dispose()
}

# The pistol, tilted so its grip (the butt) leads the swing towards the impact at the lower right.
$state = $g.Save()
$g.TranslateTransform(120, 118)
$g.RotateTransform(-35)
$gun = New-Object System.Drawing.Drawing2D.GraphicsPath
# Slide/barrel (pointing left, away from the hit).
$gun.AddRectangle((New-Object System.Drawing.RectangleF -78, -40, 128, 34))
# Trigger guard body.
$gun.AddRectangle((New-Object System.Drawing.RectangleF 4, -8, 34, 16))
$g.FillPath($white, $gun)
# Grip, angled back: the butt.
$grip = New-Object System.Drawing.Drawing2D.GraphicsPath
$grip.AddPolygon([System.Drawing.PointF[]]@(
	(New-Object System.Drawing.PointF 14, -8), (New-Object System.Drawing.PointF 50, -8),
	(New-Object System.Drawing.PointF 70, 70), (New-Object System.Drawing.PointF 34, 76)))
$g.FillPath($white, $grip)
# Trigger guard hole.
$g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
$g.FillEllipse((New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::Transparent)), 18, -4, 16, 10)
$g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceOver
$g.Restore($state)

# Impact burst where the butt lands.
$cx = 196; $cy = 196
$burst = New-Object System.Drawing.Drawing2D.GraphicsPath
$pts = New-Object System.Collections.Generic.List[System.Drawing.PointF]
for ($k = 0; $k -lt 16; $k++) {
	$ang = [Math]::PI * 2 * $k / 16
	$rad = if ($k % 2 -eq 0) { 50 } else { 20 }
	$pts.Add((New-Object System.Drawing.PointF ([float]($cx + [Math]::Cos($ang) * $rad)), ([float]($cy + [Math]::Sin($ang) * $rad))))
}
$burst.AddPolygon($pts.ToArray())
$g.FillPath((New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(235, 255, 255, 255))), $burst)

$g.Dispose()
$bmp.Save((Resolve-Path (Split-Path $Out)).Path + '\' + (Split-Path $Out -Leaf), [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
"wrote $Out"
